package cfa.mixin;

import cfa.DarknessProfiles;
import org.spongepowered.asm.mixin.Mixin;
import org.spongepowered.asm.mixin.injection.At;
import org.spongepowered.asm.mixin.injection.ModifyArg;
import org.spongepowered.asm.mixin.injection.Slice;

@Mixin(targets = "com.alaharranhonor.vd.client.DarknessPass", remap = false)
abstract class DarknessPass {
    @ModifyArg(method = "onRenderLevel", index = 0,
            slice = @Slice(from = @At(value = "CONSTANT", args = "stringValue=Keep"),
                           to = @At(value = "CONSTANT", args = "stringValue=BeamOn")),
            at = @At(value = "INVOKE", target = "Lcom/mojang/blaze3d/shaders/AbstractUniform;m_5985_(F)V"))
    private static float cfa$brightenDimPixels(float keep) {
        return DarknessProfiles.brighten(keep);
    }
}
