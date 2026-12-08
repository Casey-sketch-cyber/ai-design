"""Task 49 generation on the original C1a sampler and frozen K3 cap path."""

from dataclasses import asdict, dataclass
from pathlib import Path

import torch

from .e01 import read_json
from .e01b import file_hash, stable_hash
from .e02_ring_ladder_generation import Batch, REFERENCE, Recipe, _clip_rows, _completed
from .e02_step2_k3_generation import _flat_batch, _models
from .e02_unifold_v2_generation import GpuClocks, _cap, _environment_slowdowns, _ring_clock, _TrackedFlat
from .e02 import measure
from .methods.v3_inpainting import verify_inpaint_model
from .methods.v3_ring_ladder_engine import LadderEngine
from .methods.v3_ring_unifold_v3 import UniFoldGuidanceV3
from .methods.v3_step2_caps import step2_cap_config, step2_cap_parameters


PROBE_BRIEFS = (
    "E01-011", "E01-017", "E01-020", "E01-022", "E01-023", "E01-024", "E01-032", "E01-043",
)


@dataclass(frozen=True)
class RouteRecipe(Recipe):
    valley_high: float = 0.0
    peak_high: float = 0.0
    valley_end: float = 0.0
    peak_end: float = 0.0


def _recipe(name, valley=(0.0, 0.0), peak=(0.0, 0.0), endpoint=(0.0, 0.0)):
    return RouteRecipe(name, "c1a", guidance="unifold-v3", gamma_valley=valley[0],
                       gamma_peak=peak[0], valley_high=valley[1], peak_high=peak[1],
                       valley_end=endpoint[0], peak_end=endpoint[1])


ZERO = _recipe("zero")
RECIPES = (
    _recipe("L1_c50_p30", (0.50, 0.50), (0.30, 0.30)),
    _recipe("L1_r35_75_p40", (0.35, 0.75), (0.20, 0.40)),
    _recipe("L1_r35_100_p50", (0.35, 1.00), (0.25, 0.50)),
    _recipe("L3_c50_e25", (0.50, 0.50), (0.30, 0.30), (0.25, 0.25)),
    _recipe("L3_c50_e35", (0.50, 0.50), (0.30, 0.30), (0.35, 0.35)),
    _recipe("L3_r75_e25", (0.35, 0.75), (0.20, 0.40), (0.25, 0.25)),
    _recipe("L3_r75_e50", (0.35, 0.75), (0.20, 0.40), (0.50, 0.40)),
    _recipe("L1_r75_vonly", (0.35, 0.75)),
)
ENDPOINT_CONTROL = _recipe("L2_only_e50", endpoint=(0.50, 0.40))
SCREEN_RECIPES = (ZERO, *RECIPES, ENDPOINT_CONTROL)
MATCHED = Recipe(REFERENCE, "matched")


def generation_identity(round_index, change, k3_hash):
    files = (Path(__file__), Path(__file__).with_name("methods") / "v3_ring_unifold_v3.py",
             Path("tasks/49-codex-route-b2.md"))
    inputs = {"source": {file.name: file_hash(file) for file in files},
              "round": round_index, "change": change, "k3_config": k3_hash,
              "recipes": [asdict(recipe) for recipe in SCREEN_RECIPES]}
    return inputs, stable_hash(inputs)


class ScreenBatch(Batch):
    def __init__(self, archive, directory, recipe, revision):
        super().__init__(archive, directory, "test", recipe, revision)
        self.jobs = tuple(job for job in self.jobs
                          if job.atlas.seed == 42 and job.atlas.brief["id"] in PROBE_BRIEFS)
        if tuple(job.atlas.brief["id"] for job in self.jobs) != PROBE_BRIEFS:
            raise ValueError("Step 0 must use the eight registered seed-42 boxes")
        self.cases = tuple((job.atlas.brief, job.atlas.seed) for job in self.jobs)


class RouteEngine(LadderEngine):
    _b2 = None

    def _prepare_ring(self, contexts, pooled, generator, size):
        recipe = self.config["ladder"]
        ring, _, _ = self._ring_layout(size)
        hook = UniFoldGuidanceV3(
            self, ring, gamma_valley=(recipe["gamma_valley"], recipe["valley_high"]),
            gamma_peak=(recipe["gamma_peak"], recipe["peak_high"]),
            gamma_end=(recipe["valley_end"], recipe["peak_end"]),
        )
        self._b2 = hook
        try:
            prepared = super()._prepare_ring(contexts, pooled, generator, size)
        finally:
            self._b2 = None
        evidence = hook.evidence()
        if ([row["step"] for row in evidence["steps"]] != list(range(8, 30))
                or evidence["endpoint"]["step"] != 30):
            raise RuntimeError("Route B2 must guide steps 8–29 and process the endpoint after step 30")
        self.last_ring_ablation["guidance"] = evidence
        return prepared

    def _predict(self, latent, timestep, text, condition, control):
        state = self._ladder_prediction
        prediction = super()._predict(latent, timestep, text, condition, control)
        return prediction if self._b2 is None else self._b2(state[0], timestep, latent, prediction)

    def _denoise(self, size, generator, text, pooled, **kwargs):
        latent = super()._denoise(size, generator, text, pooled, **kwargs)
        if self._b2 is None:
            return latent
        return self._b2.correct_endpoint(latent)


def _generate(batch, jobs, device):
    with GpuClocks() as clocks:
        if batch.recipe.name == REFERENCE:
            tracked = _TrackedFlat(batch, clocks)
            _flat_batch(tracked, jobs, REFERENCE, batch.scope, device)
            tracked.finish()
            return
        config = step2_cap_config({**batch.engine_config, "ladder": asdict(batch.recipe)})
        models = _models(batch)
        engine = RouteEngine(models, batch.geometry, config, device=device, lut_path=batch.lut)
        caps = step2_cap_parameters(batch.k2, "full")
        ring_clocks = {job.atlas.identifier: _ring_clock(batch, engine, job.atlas, clocks) for job in jobs}
        inpaint = verify_inpaint_model(models)
        engine._open_inpaint()
        for job in jobs:
            print(f"{batch.scope} {job.atlas.identifier}", flush=True)
            _cap(batch, engine, job, device, clocks, ring_clocks[job.atlas.identifier], caps, inpaint)
        del engine
    torch.cuda.empty_cache()


def run_batch(batch, device, *, score=True):
    if torch.cuda.device_count() != 1 or torch.cuda.get_device_name(device) != "NVIDIA GeForce RTX 3090":
        raise ValueError("Task 49 measurements require the AutoDL RTX 3090")
    pending = tuple(job for job in batch.jobs if not _completed(batch, job)
                    or "gpu_clocks" not in read_json(job.atlas.metadata))
    if pending:
        _generate(batch, pending, device)
    if not all(_completed(batch, job) for job in batch.jobs):
        raise RuntimeError(f"Unfinished generation in {batch.scope}/{batch.recipe.name}")
    if score:
        measure(batch, batch.jobs, device)
        return _clip_rows(batch, device)
    return None


def retry_environment_timings(batch, archive, directory, device, revision):
    """Keep original scores and use the matched retiming for documented clock drops."""
    slow = _environment_slowdowns(batch)
    if not slow:
        return {}, []
    repeated = Batch(archive, directory, batch.scope, batch.recipe, revision)
    matched = {job.atlas.identifier for job in slow}
    repeated.jobs = tuple(job for job in repeated.jobs if job.atlas.identifier in matched)
    run_batch(repeated, device, score=False)
    replacements, evidence = {}, []
    for original, retry in zip(slow, repeated.jobs, strict=True):
        old, new = (read_json(job.atlas.metadata) for job in (original, retry))
        if original.atlas.identifier != retry.atlas.identifier or old["raw_sha256"] != file_hash(retry.atlas.path):
            raise ValueError(f"Retiming failed to reproduce the original atlas: {original.atlas.identifier}")
        brief, seed = original.atlas.brief["id"], original.atlas.seed
        replacements[brief, seed] = {key: new[key] for key in ("elapsed_seconds", "peak_memory_mib")}
        evidence.append({"cohort": batch.scope, "method": batch.recipe.name, "brief_id": brief, "seed": seed,
                         "previous_seconds": old["elapsed_seconds"], "retry_seconds": new["elapsed_seconds"],
                         "previous_clock": old["gpu_clocks"], "retry_clock": new["gpu_clocks"]})
    return replacements, evidence
