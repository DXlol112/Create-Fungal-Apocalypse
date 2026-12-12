package cfa.mixin;

import cfa.SporeCombat;
import com.llamalad7.mixinextras.injector.ModifyExpressionValue;
import net.minecraft.world.entity.*;
import net.minecraft.world.entity.monster.Monster;
import com.Harbinger.Spore.Sentities.Utility.Vanguard;
import org.spongepowered.asm.mixin.*;
import org.spongepowered.asm.mixin.injection.*;
import org.spongepowered.asm.mixin.injection.callback.CallbackInfoReturnable;

@Mixin(targets = "com.Harbinger.Spore.Sentities.Calamities.Sieger", remap = false)
abstract class SiegerThreshold {
    @ModifyConstant(method = "calculateDistance", constant = @Constant(doubleValue = 400.0))
    private double cfa$threshold(double original) {
        return SporeCombat.squared((Mob)(Object)this, "ranged_min", original);
    }

    @ModifyConstant(method = "calculateHeight", constant = @Constant(doubleValue = 5.0))
    private double cfa$height(double original) {
        return SporeCombat.distance((Mob)(Object)this, "height_threshold", original);
    }
}

@Mixin(targets = "com.Harbinger.Spore.Sentities.Calamities.Gazenbrecher", remap = false)
abstract class GazenThreshold {
    @ModifyConstant(method = "calculateDistance", constant = @Constant(doubleValue = 300.0))
    private double cfa$threshold(double original) {
        return SporeCombat.squared((Mob)(Object)this, "ranged_min", original);
    }

    @ModifyConstant(method = "calculateHeight", constant = @Constant(doubleValue = 5.0))
    private double cfa$height(double original) {
        return SporeCombat.distance((Mob)(Object)this, "height_threshold", original);
    }
}

@Mixin(targets = "com.Harbinger.Spore.Sentities.EvolvedInfected.Nuclealave", remap = false)
abstract class NucleaThreshold {
    @ModifyConstant(method = "canDoRangedAttacks", constant = @Constant(doubleValue = 100.0))
    private double cfa$threshold(double original) {
        return SporeCombat.squared((Mob)(Object)this, "ranged_min", original);
    }
}

@Mixin(targets = "com.Harbinger.Spore.Sentities.EvolvedInfected.Spitter", remap = false)
abstract class SpitterThreshold {
    @ModifyConstant(method = {"switchyFar", "switchyClose"}, constant = @Constant(doubleValue = 32.0))
    private double cfa$threshold(double original) {
        return SporeCombat.squared((Mob)(Object)this, "ranged_min", original);
    }
}

@Mixin(targets = "com.Harbinger.Spore.Sentities.EvolvedInfected.Brute$1", remap = false)
abstract class BruteThreshold {
    @Shadow @Final private com.Harbinger.Spore.Sentities.EvolvedInfected.Brute this$0;

    @ModifyConstant(method = "m_8036_", constant = @Constant(doubleValue = 200.0))
    private double cfa$threshold(double original) {
        return SporeCombat.squared(this$0, "ranged_min", original);
    }
}
