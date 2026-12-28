package cfa.mixin;

import com.llamalad7.mixinextras.injector.ModifyReturnValue;
import net.minecraft.resources.ResourceLocation;
import org.spongepowered.asm.mixin.Mixin;
import org.spongepowered.asm.mixin.injection.At;

@Mixin(targets = "software.bernie.geckolib.loading.FileLoader", remap = false)
abstract class BaseballBatAnimation {
    @ModifyReturnValue(method = "getFileContents", at = @At("RETURN"))
    private static String cfa$fixBatRoll(String json, ResourceLocation resource) {
        // LRTactical 0.4.3 has two invalid Molang values on melee_3's camera roll.
        if ("lrtactical:animations/melee/baseball_bat.animation.json".equals(resource.toString())) {
            return json.replace("\"0-\"", "0");
        }
        return json;
    }
}
