"""Apply the registered RK1 and RK1J changes exclusively to the R0 ring."""

from .v3_panel_fix_engine import PanelFixEngine
from .v3_ring_k1_prompts import RingK1PromptMixin


class RingK1Engine(RingK1PromptMixin, PanelFixEngine):
    """The R0 topology and K2 cap code are used by both new ring recipes."""

    _ring_texture_hook = None
    _ring_texture_index = 0
    last_ring_guidance = None

    def _prepare_ring(self, contexts, pooled, generator, size):
        self.last_ring_guidance = None
        if not self.config.get("ring_k1_texture"):
            return super()._prepare_ring(contexts, pooled, generator, size)

        from .v3_ring_k1_guidance import ring_texture_guidance

        layout, _, _ = self._ring_layout(size)
        self._ring_texture_hook = ring_texture_guidance(self, layout)
        self._ring_texture_index = 0
        try:
            result = super()._prepare_ring(contexts, pooled, generator, size)
            if self._ring_texture_index != self.config["steps"]:
                raise RuntimeError("RK1J did not use the original R0 DDIM steps")
            self.last_ring_guidance = self._ring_texture_hook.evidence()
            return result
        finally:
            self._ring_texture_hook = None

    def _predict(self, latent, timestep, text, condition, control):
        prediction = super()._predict(latent, timestep, text, condition, control)
        if self._ring_texture_hook is None:
            return prediction
        index = self._ring_texture_index
        self._ring_texture_index += 1
        return self._ring_texture_hook(index, timestep, latent, prediction)
