package cfa.mixin;

import cfa.CollisionCandidates;
import com.Harbinger.Spore.Sentities.BasicInfected.InfectedHuman;
import me.jellysquid.mods.lithium.common.entity.pushable.EntityPushablePredicate;
import net.minecraft.server.level.ServerLevel;
import net.minecraft.util.ClassInstanceMultiMap;
import net.minecraft.world.entity.Entity;
import net.minecraft.world.level.Level;
import net.minecraft.world.level.entity.EntitySection;
import net.minecraft.world.phys.AABB;
import org.spongepowered.asm.mixin.Dynamic;
import org.spongepowered.asm.mixin.Mixin;
import org.spongepowered.asm.mixin.injection.At;
import org.spongepowered.asm.mixin.injection.Redirect;

import java.util.ArrayList;
import java.util.Iterator;
import java.util.RandomAccess;

@Mixin(value = EntitySection.class, priority = 1100, remap = false)
abstract class HordeNeighbors {
    // Radium's dense-section pass. Leave its filtered list, push predicate, pair order,
    // collision response and cramming threshold intact. Optional when Radium disables the hook.
    @Dynamic
    @Redirect(method = "collectPushableEntities", require = 0, at = @At(value = "INVOKE",
            target = "Lnet/minecraft/util/ClassInstanceMultiMap;iterator()Ljava/util/Iterator;"))
    private Iterator<?> cfa$nearby(ClassInstanceMultiMap<?> map, Level world, Entity source, AABB area,
                                    EntityPushablePredicate<?> test, ArrayList<Entity> result) {
        if (world instanceof ServerLevel && source instanceof InfectedHuman && map.size() >= 24) {
            var entities = ((SectionMembers) map).cfa$members();
            if (entities instanceof RandomAccess) return new CollisionCandidates(entities, area);
        }
        return map.iterator();
    }
}
