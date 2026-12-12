package cfa.mixin;

import org.spongepowered.asm.mixin.Mixin;
import org.spongepowered.asm.mixin.Shadow;
import org.spongepowered.asm.mixin.injection.At;
import org.spongepowered.asm.mixin.injection.Inject;
import org.spongepowered.asm.mixin.injection.callback.CallbackInfo;

@Mixin(targets = "com.tom.createores.CreateOreExcavation", remap = false)
abstract class OreVeinOverlay {
    @Shadow public static boolean journeyMap;

    @Inject(method = "<init>", at = @At("RETURN"))
    private void cfa$disableLegacyMapOverlay(CallbackInfo ci) {
        // This COE release links its optional vein overlay against the removed JourneyMap 5 API.
        journeyMap = false;
    }
}
