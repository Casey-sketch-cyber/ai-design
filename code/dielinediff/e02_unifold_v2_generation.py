"""GPU generation and timing evidence for the frozen Task 45 cohorts."""

from dataclasses import asdict
from statistics import median
from subprocess import PIPE, Popen, TimeoutExpired
from threading import Event, Thread
from time import monotonic
import json
import os

import torch

from .e01 import read_json, write_json
from .e01b import file_hash
from .e02 import measure
from .e02_capfix_ring import bytes_digest, rgb_pixels
from .e02_ring_ladder_generation import Batch, REFERENCE, _clip_rows, _completed, _validate_rng
from .e02_step2_k3_generation import _flat_batch, _models, _record, _ring, _ring_files, _timing_finish, _timing_start
from .methods.v3_inpainting import verify_inpaint_model
from .methods.v3_ring_ladder_engine import LadderEngine
from .methods.v3_ring_unifold_v2 import GUIDE_STEPS, UniFoldGuidanceV2
from .methods.v3_step2_caps import step2_cap_config, step2_cap_parameters


PROBE_BRIEFS = ("E01-011", "E01-020", "E01-023", "E01-032", "E01-043")
CLOCK_FIELDS = ("clocks.sm", "clocks.mem", "temperature.gpu", "power.draw")


class ProbeBatch(Batch):
    """Use only the five registered Step 0 cases, in the regular archive layout."""

    def __init__(self, k3, directory, recipe, revision):
        super().__init__(k3, directory, "test", recipe, revision)
        self.jobs = tuple(job for job in self.jobs if job.atlas.seed == 42 and job.atlas.brief["id"] in PROBE_BRIEFS)
        if tuple(job.atlas.brief["id"] for job in self.jobs) != PROBE_BRIEFS:
            raise ValueError("Step 0 requires exactly the five registered development briefs")


class V2Engine(LadderEngine):
    """Add v2 during the C1a ring only, with the original sampler and K3 caps."""

    _v2 = None

    def _prepare_ring(self, contexts, pooled, generator, size):
        recipe = self.config["ladder"]
        ring, _, _ = self._ring_layout(size)
        hook = UniFoldGuidanceV2(self, ring, gamma_valley=recipe["gamma_valley"], gamma_peak=recipe["gamma_peak"])
        self._v2 = hook
        try:
            result = super()._prepare_ring(contexts, pooled, generator, size)
        finally:
            self._v2 = None
        evidence = hook.evidence()
        if tuple(row["step"] for row in evidence["steps"]) != tuple(GUIDE_STEPS):
            raise RuntimeError("UniFold v2 must execute all nine registered guidance steps")
        self.last_ring_ablation["guidance"] = evidence
        return result

    def _predict(self, latent, timestep, text, condition, control):
        state = self._ladder_prediction
        prediction = super()._predict(latent, timestep, text, condition, control)
        if self._v2 is None:
            return prediction
        if state is None:
            raise RuntimeError("The v2 hook may only run in the original C1a ring sampler")
        return self._v2(state[0], timestep, latent, prediction)


class GpuClocks:
    """Sample device clocks during GPU work without timing a telemetry subprocess per case."""

    def __init__(self):
        self.samples = []
        self.initial = Event()

    def _read(self):
        for line in self.process.stdout:
            fields = line.strip().split(",")
            if len(fields) != len(CLOCK_FIELDS):
                continue
            try:
                values = tuple(float(field) for field in fields)
            except ValueError:
                continue
            self.samples.append((monotonic(), values))
            self.initial.set()

    def __enter__(self):
        # The AutoDL RTX 3090 runner exposes one physical device.
        self.process = Popen(
            ["nvidia-smi", "-i", "0", "--query-gpu=" + ",".join(CLOCK_FIELDS),
             "--format=csv,noheader,nounits", "--loop-ms=1000"],
            stdout=PIPE, text=True, bufsize=1,
        )
        self.thread = Thread(target=self._read, daemon=True)
        self.thread.start()
        if not self.initial.wait(8):
            self.__exit__(None, None, None)
            raise RuntimeError("nvidia-smi failed to provide clock and temperature samples")
        return self

    def __exit__(self, *exception):
        self.process.terminate()
        try:
            self.process.wait(timeout=3)
        except TimeoutExpired:
            self.process.kill()
            self.process.wait()
        self.thread.join(timeout=3)
        self.process.stdout.close()

    def interval(self, start):
        stop = monotonic()
        values = [row for timestamp, row in self.samples if start <= timestamp <= stop]
        if not values:
            raise RuntimeError("No GPU clock samples were recorded for a timed diffusion phase")
        return {"samples": len(values), **{
            field: median(column) for field, column in zip(CLOCK_FIELDS, zip(*values, strict=True), strict=True)
        }}


def _ring_clock(batch, engine, atlas, clocks):
    cache, sidecar = _ring_files(batch, atlas, batch.scope)
    telemetry = sidecar.with_suffix(".gpu.json")
    if not telemetry.is_file():
        # A failure between cache publication and telemetry publication must
        # repeat that ring's timing on the same server before reuse.
        if sidecar.is_file():
            sidecar.unlink()
        began = monotonic()
        _, proof, _, _ = _ring(batch, engine, atlas, batch.scope, create=True)
        write_json(telemetry, {"cache_sha256": proof["cache_sha256"], "gpu": clocks.interval(began)})
    measured = read_json(telemetry)
    if not sidecar.is_file() or measured["cache_sha256"] != file_hash(cache):
        raise ValueError(f"Clock evidence belongs to a different ring: {atlas.identifier}")
    return measured["gpu"]


def _cap(batch, engine, job, device, clocks, ring_gpu, caps, inpaint):
    atlas = job.atlas
    prepared, ring, body, side = _ring(batch, engine, atlas, batch.scope, create=False)
    _validate_rng(batch, atlas, ring)
    began = monotonic()
    timer = _timing_start(device)
    image, details = engine.generate_caps(atlas.brief, prepared, caps)
    cap_seconds, cap_peak = _timing_finish(device, timer)
    cap_gpu = clocks.interval(began)
    expected = batch.dedup_plan((atlas.brief,))[atlas.brief["id"]]
    prompts = details["cap_route_prompts"]
    if set(prompts) != {"T", "Btm"} or any(row["negative_removed"] != expected for row in prompts.values()):
        raise ValueError(f"Cap prompts changed from K3: {atlas.identifier}")
    rgb = rgb_pixels(image)
    if (bytes_digest(rgb[body]) != ring["body_rgb_sha256"]
            or bytes_digest(rgb[side]) != ring["ring_supported_rgb_sha256"]
            or bytes_digest(prepared.frozen_latent.detach().cpu().numpy()) != ring["latent_sha256"]
            or bytes_digest(prepared.rng_state.detach().cpu().numpy()) != ring["rng_state_sha256"]):
        raise RuntimeError(f"The K3 cap path changed its frozen ring evidence: {atlas.identifier}")
    _record(batch, atlas, image, device, cap_seconds + ring["ring_elapsed_seconds"],
            max(cap_peak, ring["ring_peak_memory_mib"]), ring=ring, candidate=caps, details=details,
            cap_elapsed_seconds=cap_seconds, inpaint_model=inpaint, gpu_clocks={"ring": ring_gpu, "caps": cap_gpu})


def _generate(batch, jobs, device):
    with GpuClocks() as clocks:
        if batch.recipe.name == REFERENCE:
            # Task 34's exact matched baseline, with telemetry attached to its
            # registered per-box boundaries by the read-only observer.
            tracked = _TrackedFlat(batch, clocks)
            _flat_batch(tracked, jobs, REFERENCE, batch.scope, device)
            tracked.finish()
            return
        recipe = asdict(batch.recipe)
        config = step2_cap_config({**batch.engine_config, "ladder": recipe})
        engine = V2Engine(_models(batch), batch.geometry, config, device=device, lut_path=batch.lut)
        caps = step2_cap_parameters(batch.k2, "full")
        ring_clocks = {job.atlas.identifier: _ring_clock(batch, engine, job.atlas, clocks) for job in jobs}
        inpaint = verify_inpaint_model(_models(batch))
        engine._open_inpaint()
        for job in jobs:
            _cap(batch, engine, job, device, clocks, ring_clocks[job.atlas.identifier], caps, inpaint)
        del engine
    torch.cuda.empty_cache()


class _TrackedFlat:
    """Observe frozen matched-baseline slots for the conditional phase check."""

    def __init__(self, batch, clocks):
        self.__dict__.update(vars(batch))
        self.batch, self.clocks, self.previous = batch, clocks, None

    def start(self, cohort, atlas):
        self.batch.start(cohort, atlas)
        self.finish()
        self.previous = atlas, monotonic()

    def finish(self):
        if self.previous is None:
            return
        atlas, start = self.previous
        record = read_json(atlas.metadata)
        record["gpu_clocks"] = {"flat": self.clocks.interval(start)}
        write_json(atlas.metadata, record)
        self.previous = None


def _diagnostics(batch):
    """Export per-step evidence from the same immutable atlas checkpoints."""
    path = batch.output / f"{batch.scope}-guidance.jsonl"
    temporary = path.with_suffix(f".{os.getpid()}.tmp")
    with temporary.open("w", encoding="utf-8", newline="\n") as stream:
        for job in batch.jobs:
            atlas = job.atlas
            meta = read_json(atlas.metadata)
            if "gpu_clocks" not in meta:
                raise ValueError(f"GPU clocks missing for {atlas.identifier}")
            if batch.recipe.name == REFERENCE:
                continue
            evidence = meta["ring"]["ring_ablation"]["guidance"]
            for step in evidence["steps"]:
                row = {"method": atlas.method, "cohort": batch.scope,
                       "brief_id": atlas.brief["id"], "seed": atlas.seed, **step}
                stream.write(json.dumps(row, allow_nan=False, separators=(",", ":")) + "\n")
    temporary.replace(path)


def run_batch_v2(batch, device, *, score):
    if torch.cuda.device_count() != 1 or torch.cuda.get_device_name(device) != "NVIDIA GeForce RTX 3090":
        raise ValueError("Task 45 requires the registered AutoDL RTX 3090")
    pending = tuple(job for job in batch.jobs if not _completed(batch, job)
                    or "gpu_clocks" not in read_json(job.atlas.metadata))
    if pending:
        _generate(batch, pending, device)
    if not all(_completed(batch, job) for job in batch.jobs):
        raise RuntimeError(f"Unfinished generation in {batch.scope}/{batch.recipe.name}")
    if batch.recipe.name != REFERENCE:
        _diagnostics(batch)
    if not score:
        return None
    measure(batch, batch.jobs, device)
    return _clip_rows(batch, device)


def _clock_drop(previous, current):
    for phase in previous.keys() & current.keys():
        if any(current[phase][field] < previous[phase][field] for field in CLOCK_FIELDS[:2]):
            return True
    return False


def _environment_slowdowns(batch):
    """Find sustained >60 s blocks with a clock drop from a preceding normal block."""
    records = [(job, read_json(job.atlas.metadata)) for job in batch.jobs]
    normal = None
    slow = []
    rerun = []
    for job, meta in records:
        if meta["elapsed_seconds"] <= 60:
            if len(slow) > 1:
                rerun.extend(slow)
            normal, slow = meta["gpu_clocks"], []
        elif normal is not None and _clock_drop(normal, meta["gpu_clocks"]):
            slow.append(job)
        else:
            if len(slow) > 1:
                rerun.extend(slow)
            slow = []
    if len(slow) > 1:
        rerun.extend(slow)
    return rerun


def retry_environment_timings(batch, archive, directory, device, revision):
    """Re-time only documented slow blocks, retaining both original and repeat traces."""
    slow = _environment_slowdowns(batch)
    if not slow:
        return {}, []
    repeated = Batch(archive, directory, batch.scope, batch.recipe, revision)
    matched = {job.atlas.identifier for job in slow}
    repeated.jobs = tuple(job for job in repeated.jobs if job.atlas.identifier in matched)
    run_batch_v2(repeated, device, score=False)
    result, evidence = {}, []
    for original, retry in zip(slow, repeated.jobs, strict=True):
        old, new = (read_json(job.atlas.metadata) for job in (original, retry))
        if old["raw_sha256"] != file_hash(retry.atlas.path) or original.atlas.identifier != retry.atlas.identifier:
            raise ValueError(f"Timing rerun did not reproduce the original atlas: {original.atlas.identifier}")
        updates = {key: new[key] for key in ("elapsed_seconds", "peak_memory_mib")}
        result[original.atlas.brief["id"], original.atlas.seed] = updates
        evidence.append({"method": original.atlas.method, "brief_id": original.atlas.brief["id"],
                         "seed": original.atlas.seed, "previous_seconds": old["elapsed_seconds"],
                         "retry_seconds": new["elapsed_seconds"], "previous_clock": old["gpu_clocks"],
                         "retry_clock": new["gpu_clocks"]})
    return result, evidence
