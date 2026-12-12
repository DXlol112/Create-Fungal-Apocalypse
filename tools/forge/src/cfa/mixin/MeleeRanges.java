package cfa.mixin;

import cfa.SporeCombat;
import com.llamalad7.mixinextras.injector.ModifyExpressionValue;
import net.minecraft.world.entity.*;
import net.minecraft.world.entity.monster.Monster;
import com.Harbinger.Spore.Sentities.Utility.Vanguard;
import org.spongepowered.asm.mixin.*;
import org.spongepowered.asm.mixin.injection.*;
import org.spongepowered.asm.mixin.injection.callback.CallbackInfoReturnable;

@Mixin(targets = "com.Harbinger.Spore.Sentities.AI.CustomMeleeAttackGoal", remap = false)
abstract class CustomMeleeReach {
    @Shadow @Final protected PathfinderMob mob;

    @ModifyExpressionValue(method = "*", at = @At(value = "INVOKE",
            target = "Lcom/Harbinger/Spore/Sentities/AI/CustomMeleeAttackGoal;getAttackReachSqr(Lnet/minecraft/world/entity/LivingEntity;)D"))
    private double cfa$reach(double original) {
        return SporeCombat.squared(mob, "melee_reach", original);
    }
}

@Mixin(targets = "com.Harbinger.Spore.Sentities.AI.AOEMeleeAttackGoal", remap = false)
abstract class AreaMeleeReach {
    @Shadow @Final protected PathfinderMob mob;

    @ModifyExpressionValue(method = "*", at = @At(value = "INVOKE",
            target = "Lcom/Harbinger/Spore/Sentities/AI/AOEMeleeAttackGoal;getAttackReachSqr(Lnet/minecraft/world/entity/LivingEntity;)D"))
    private double cfa$reach(double original) {
        return SporeCombat.squared(mob, "melee_reach", original);
    }

    @ModifyExpressionValue(method = "checkAndPerformAttack", at = @At(value = "FIELD",
            target = "Lcom/Harbinger/Spore/Sentities/AI/AOEMeleeAttackGoal;box:D"))
    private double cfa$area(double original) {
        return SporeCombat.distance(mob, "melee_area", original);
    }
}

@Mixin(targets = "net.minecraft.world.entity.ai.goal.MeleeAttackGoal", remap = false)
abstract class VanillaMeleeReach {
    @Shadow @Final protected PathfinderMob f_25540_;

    @ModifyExpressionValue(method = "*", at = @At(value = "INVOKE",
            target = "Lnet/minecraft/world/entity/ai/goal/MeleeAttackGoal;m_6639_(Lnet/minecraft/world/entity/LivingEntity;)D"))
    private double cfa$reach(double original) {
        return SporeCombat.squared(f_25540_, "melee_reach", original);
    }
}
