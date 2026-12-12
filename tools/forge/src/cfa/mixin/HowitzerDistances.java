package cfa.mixin;

import cfa.SporeCombat;
import com.llamalad7.mixinextras.injector.ModifyExpressionValue;
import net.minecraft.world.entity.*;
import net.minecraft.world.entity.monster.Monster;
import com.Harbinger.Spore.Sentities.Utility.Vanguard;
import org.spongepowered.asm.mixin.*;
import org.spongepowered.asm.mixin.injection.*;
import org.spongepowered.asm.mixin.injection.callback.CallbackInfoReturnable;

@Mixin(targets = "com.Harbinger.Spore.Sentities.Calamities.Howitzer$1", remap = false)
abstract class HowitzerLeap {
    @Redirect(method = "m_8036_", at = @At(value = "INVOKE",
            target = "Lcom/Harbinger/Spore/Sentities/Calamities/Howitzer;isInMeleeRange()Z"))
    private boolean cfa$withinThreshold(com.Harbinger.Spore.Sentities.Calamities.Howitzer mob) {
        LivingEntity target = mob.m_5448_();
        return target != null && mob.m_20280_(target) < SporeCombat.squared(mob, "leap_max", 200.0);
    }
}

@Mixin(targets = "com.Harbinger.Spore.Sentities.Calamities.Howitzer$3", remap = false)
abstract class HowitzerFire {
    @Redirect(method = "m_8036_", at = @At(value = "INVOKE",
            target = "Lcom/Harbinger/Spore/Sentities/Calamities/Howitzer;isInMeleeRange()Z"))
    private boolean cfa$withinThreshold(com.Harbinger.Spore.Sentities.Calamities.Howitzer mob) {
        LivingEntity target = mob.m_5448_();
        return target != null && mob.m_20280_(target) < SporeCombat.squared(mob, "ranged_min", 200.0);
    }
}

@Mixin(targets = "com.Harbinger.Spore.Sentities.AI.LeapGoal", remap = false)
abstract class LeapStart {
    @Shadow @Final private Mob mob;

    @ModifyConstant(method = "m_8036_", constant = @Constant(doubleValue = 32.0))
    private double cfa$minimum(double original) {
        return SporeCombat.squared(mob, "leap_min", original);
    }
}

@Mixin(targets = "com.Harbinger.Spore.Sentities.Calamities.Howitzer", remap = false)
abstract class HowitzerStomp {
    @ModifyArg(method = "m_5639_", index = 2, at = @At(value = "INVOKE",
            target = "Lcom/Harbinger/Spore/Sentities/Calamities/Howitzer;damageStomp(Lnet/minecraft/world/level/Level;Lnet/minecraft/core/BlockPos;DD)V"))
    private double cfa$blockRadius(double original) {
        return SporeCombat.distance((Mob)(Object)this, "stomp_blocks", original);
    }

    @ModifyArg(method = "m_5639_", index = 3, at = @At(value = "INVOKE",
            target = "Lcom/Harbinger/Spore/Sentities/Calamities/Howitzer;damageStomp(Lnet/minecraft/world/level/Level;Lnet/minecraft/core/BlockPos;DD)V"))
    private double cfa$entityRadius(double original) {
        return SporeCombat.distance((Mob)(Object)this, "stomp_entities", original);
    }
}
