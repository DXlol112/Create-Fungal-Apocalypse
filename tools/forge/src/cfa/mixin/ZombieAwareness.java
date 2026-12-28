package cfa.mixin;

import com.corosus.zombieawareness.EntityScent;
import net.minecraft.world.entity.Entity;
import net.minecraft.world.level.Level;
import net.minecraft.world.phys.AABB;
import org.spongepowered.asm.mixin.Mixin;
import org.spongepowered.asm.mixin.injection.At;
import org.spongepowered.asm.mixin.injection.Redirect;

import java.util.List;

@Mixin(targets = "com.corosus.zombieawareness.ZAUtil", remap = false)
abstract class ZombieAwareness {
    // The original loop only consumes EntityScent. Keep its radius, RNG and sound rules.
    @Redirect(method = "getSenseNearEntity", at = @At(value = "INVOKE",
            target = "Lnet/minecraft/world/level/Level;m_45933_(Lnet/minecraft/world/entity/Entity;Lnet/minecraft/world/phys/AABB;)Ljava/util/List;"))
    private static List<EntityScent> cfa$scents(Level level, Entity source, AABB area) {
        return level.m_6443_(EntityScent.class, area, scent -> scent != source && !scent.m_5833_());
    }
}
