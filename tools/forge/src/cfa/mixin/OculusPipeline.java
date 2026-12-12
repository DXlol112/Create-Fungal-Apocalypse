package cfa.mixin;

import cfa.DarknessProfiles;
import net.irisshaders.iris.Iris;
import net.irisshaders.iris.pipeline.IrisRenderingPipeline;
import net.irisshaders.iris.pipeline.WorldRenderingPipeline;
import org.spongepowered.asm.mixin.Mixin;
import org.spongepowered.asm.mixin.injection.At;
import org.spongepowered.asm.mixin.injection.Inject;
import org.spongepowered.asm.mixin.injection.callback.CallbackInfoReturnable;

@Mixin(value = Iris.class, remap = false)
abstract class OculusPipeline {
    // Startup and reload both build a pipeline. Failed compilation returns the vanilla pipeline.
    @Inject(method = "createPipeline", at = @At("RETURN"))
    private static void cfa$select(CallbackInfoReturnable<WorldRenderingPipeline> result) {
        DarknessProfiles.select(result.getReturnValue() instanceof IrisRenderingPipeline, Iris.getCurrentPackName());
    }
}
