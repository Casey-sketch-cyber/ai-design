"""Ring-only routes and guidance with the unchanged K3 cap engine."""

from .v3_ring_k1_guidance import ring_texture_guidance
from .v3_ring_ladder_routing import (
    RingLadderRouting,
    ring_ladder_attention,
    ring_ladder_codec,
    ring_ladder_conditions,
    ring_ladder_schedule,
)
from .v3_step2_caps import Step2CapEngine


class LadderEngine(Step2CapEngine):
    """Limit all Task 41 changes to the original 30-step ring denoising pass."""

    _ladder_prediction = None

    def _conditions(self, brief):
        contexts, pooled, self._ring_prompts = ring_ladder_conditions(self, brief, self.config["ladder"]["frontend"])
        return contexts, pooled

    def _prepare_ring(self, contexts, pooled, generator, size):
        if self.config.get("share_attention"):
            raise ValueError("The frozen K3 caps do not consume a ring attention bank")
        if self._controlnet is not None:
            self._controlnet.to("cpu")
        ring, _, caps = self._ring_layout(size)
        unet, vae = self.pipe.unet, self.pipe.vae
        recipe = self.config["ladder"]
        frontend = recipe["frontend"]
        schedule = ring_ladder_schedule(frontend, self.config["steps"])
        routing = RingLadderRouting(self.topology, ring, frontend)
        hook = None
        if recipe["guidance"] == "rk1j":
            hook = ring_texture_guidance(self, ring)
        elif recipe["guidance"] == "unifold":
            from .v3_ring_unifold import UniFoldGuidance

            hook = UniFoldGuidance(self, ring, gamma_valley=recipe["gamma_valley"],
                                   gamma_peak=recipe["gamma_peak"], sensor=recipe["sensor"])
        with ring_ladder_codec(unet, vae, reflect_y=recipe["reflect_y"]):
            with ring_ladder_attention((unet,), routing, contexts, schedule) as attention:
                self._ladder_prediction = (0, attention, hook)
                try:
                    latent = self._denoise((ring.width_px, ring.height_px), generator, contexts[0], pooled)
                    if self._ladder_prediction[0] != self.config["steps"]:
                        raise RuntimeError("Ring ladder must execute the original number of SDXL steps")
                finally:
                    self._ladder_prediction = None
            image = self._rgb(latent)
        guidance = hook.evidence() if hook is not None else None
        if recipe["sensor"] and [reading["step"] for reading in guidance["sensor_steps"]] != [16, 21, 25]:
            raise RuntimeError("C5 must take exactly the three registered RGB readings")
        self.last_ring_ablation = {
            "recipe": recipe, "prompts": self._ring_prompts, "attention_schedule": list(schedule),
            "guidance": guidance,
        }
        return ring, caps, None, latent, image

    def _predict(self, latent, timestep, text, condition, control):
        state = self._ladder_prediction
        if state is None:
            return super()._predict(latent, timestep, text, condition, control)
        index, attention, hook = state
        attention.set_phase(index)
        prediction = super()._predict(latent, timestep, text, condition, control)
        self._ladder_prediction = (index + 1, attention, hook)
        return prediction if hook is None else hook(index, timestep, latent, prediction)
