package cfa.mixin;

import cfa.SporeCombat;
import com.llamalad7.mixinextras.injector.ModifyExpressionValue;
import net.minecraft.world.entity.*;
import net.minecraft.world.entity.monster.Monster;
import com.Harbinger.Spore.Sentities.Utility.Vanguard;
import com.Harbinger.Spore.Sentities.AI.CalamitiesAI.ScatterShotRangedGoal;
import net.minecraft.world.entity.monster.RangedAttackMob;
import org.spongepowered.asm.mixin.*;
import org.spongepowered.asm.mixin.injection.*;
import org.spongepowered.asm.mixin.injection.callback.CallbackInfoReturnable;

@Mixin(targets = "com.Harbinger.Spore.Sentities.AI.CalamitiesAI.ScatterShotRangedGoal", remap = false)
abstract class ScatterRange {
    @Shadow @Final private Mob mob;

    @Inject(method = "m_8036_", at = @At("HEAD"), cancellable = true)
    private void cfa$checkStart(CallbackInfoReturnable<Boolean> result) {
        if (!SporeCombat.canStart(mob)) result.setReturnValue(false);
    }

    @ModifyExpressionValue(method = "m_8037_", at = @At(value = "FIELD",
            target = "Lcom/Harbinger/Spore/Sentities/AI/CalamitiesAI/ScatterShotRangedGoal;attackRadiusSqr:F"))
    private float cfa$approach(float original) {
        return (float) SporeCombat.squared(mob, "ranged_approach", original);
    }
}

@Mixin(targets = "com.Harbinger.Spore.Sentities.AI.AerialRangedGoal", remap = false)
abstract class AerialRange extends ScatterShotRangedGoal {
    protected AerialRange(RangedAttackMob mob, double speed, int interval, float range, int min, int max) {
        super(mob, speed, interval, range, min, max);
    }

    @ModifyExpressionValue(method = {"m_8036_", "m_8037_"}, at = @At(value = "FIELD",
            target = "Lcom/Harbinger/Spore/Sentities/AI/AerialRangedGoal;attackRadiusSqr:F"))
    private float cfa$approach(float original) {
        return (float) SporeCombat.squared(mob, "ranged_approach", original);
    }
}

@Mixin(targets = "net.minecraft.world.entity.ai.goal.RangedAttackGoal", remap = false)
abstract class VanillaRangedRange {
    @Shadow @Final private Mob f_25757_;

    @Inject(method = "m_8036_", at = @At("HEAD"), cancellable = true)
    private void cfa$checkStart(CallbackInfoReturnable<Boolean> result) {
        if (!SporeCombat.canStart(f_25757_)) result.setReturnValue(false);
    }

    @ModifyExpressionValue(method = "m_8037_", at = @At(value = "FIELD",
            target = "Lnet/minecraft/world/entity/ai/goal/RangedAttackGoal;f_25766_:F"))
    private float cfa$approach(float original) {
        String key = (f_25757_ instanceof com.Harbinger.Spore.Sentities.Organoids.Usurper
                || f_25757_ instanceof com.Harbinger.Spore.Sentities.EvolvedInfected.Spitter && original == 25f)
                ? "secondary_approach" : "ranged_approach";
        return (float) SporeCombat.squared(f_25757_, key, original);
    }
}

@Mixin(targets = "net.minecraft.world.entity.ai.goal.RangedCrossbowAttackGoal", remap = false)
abstract class CrossbowRange {
    @Shadow @Final private Monster f_25805_;

    @Inject(method = "m_8036_", at = @At("HEAD"), cancellable = true)
    private void cfa$checkStart(CallbackInfoReturnable<Boolean> result) {
        if (!SporeCombat.canStart(f_25805_)) result.setReturnValue(false);
    }

    @ModifyExpressionValue(method = "m_8037_", at = @At(value = "FIELD",
            target = "Lnet/minecraft/world/entity/ai/goal/RangedCrossbowAttackGoal;f_25808_:F"))
    private float cfa$approach(float original) {
        return (float) SporeCombat.squared(f_25805_, "ranged_approach", original);
    }
}

@Mixin(targets = "com.Harbinger.Spore.Sentities.Utility.Vanguard$VanguardRangedCrossbowAttackGoal", remap = false)
abstract class VanguardRange {
    @Shadow @Final private Vanguard mob;

    @Inject(method = "m_8036_", at = @At("HEAD"), cancellable = true)
    private void cfa$checkStart(CallbackInfoReturnable<Boolean> result) {
        if (!SporeCombat.canStart(mob)) result.setReturnValue(false);
    }

    @ModifyExpressionValue(method = "m_8037_", at = @At(value = "FIELD",
            target = "Lcom/Harbinger/Spore/Sentities/Utility/Vanguard$VanguardRangedCrossbowAttackGoal;attackRadiusSqr:F"))
    private float cfa$approach(float original) {
        return (float) SporeCombat.squared(mob, "ranged_approach", original);
    }
}
