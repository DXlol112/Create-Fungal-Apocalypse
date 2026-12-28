package cfa;

import com.Harbinger.Spore.Core.SConfig;
import com.Harbinger.Spore.Sentities.BasicInfected.InfectedHuman;
import net.minecraft.server.level.ServerLevel;
import net.minecraft.world.entity.LivingEntity;
import net.minecraft.world.entity.Mob;
import net.minecraft.world.entity.ai.goal.target.NearestAttackableTargetGoal;
import net.minecraft.world.phys.AABB;
import net.minecraftforge.common.MinecraftForge;
import net.minecraftforge.event.TickEvent;
import net.minecraftforge.event.entity.EntityJoinLevelEvent;
import net.minecraftforge.event.entity.EntityTeleportEvent;
import net.minecraftforge.event.server.ServerStoppedEvent;
import org.valkyrienskies.mod.common.VSGameUtilsKt;

import java.util.*;
import java.util.function.Predicate;

/** Share the broad phase only. Spore and vanilla still test every candidate for each attacker. */
public final class HordeTargetsGoal extends NearestAttackableTargetGoal<LivingEntity> {
    private record Cell(ServerLevel level, int x, int y, int z, int range) {}
    private static final Map<Cell, List<LivingEntity>> grid = new HashMap<>();
    static long hits;

    public HordeTargetsGoal(Mob owner, Class<LivingEntity> type, boolean sight, Predicate<LivingEntity> test) {
        super(owner, type, sight, test);
    }

    static void register() {
        var bus = MinecraftForge.EVENT_BUS;
        bus.addListener(HordeTargetsGoal::tick);
        bus.addListener(HordeTargetsGoal::spawn);
        bus.addListener(HordeTargetsGoal::teleport);
        bus.addListener(HordeTargetsGoal::stop);
    }

    private static void tick(TickEvent.ServerTickEvent event) {
        if (event.phase == TickEvent.Phase.END) grid.clear();
    }

    private static void spawn(EntityJoinLevelEvent event) {
        if (event.getLevel() instanceof ServerLevel level && level.m_7654_().m_18695_()
                && event.getEntity() instanceof LivingEntity) grid.clear();
    }

    private static void teleport(EntityTeleportEvent event) {
        if (event.getEntity().m_9236_() instanceof ServerLevel level && level.m_7654_().m_18695_()) grid.clear();
    }

    private static void stop(ServerStoppedEvent event) {
        grid.clear();
        hits = 0;
    }

    @Override
    protected void m_26073_() {
        double range = m_7623_();
        if (!HordeNavigation.enabled() || !(f_26135_.m_9236_() instanceof ServerLevel level)
                || !level.m_7654_().m_18695_() || !(range > 0 && range <= 32) || grid.size() >= 256
                || SConfig.SERVER.whitelist.get().contains(f_26135_.m_20078_())) {
            super.m_26073_();
            return;
        }
        var pos = f_26135_.m_20183_();
        var cell = new Cell(level, pos.m_123341_() >> 3, pos.m_123342_() >> 3, pos.m_123343_() >> 3,
                HordeNavigation.envelope(range));
        var nearby = grid.get(cell);
        AABB box = m_7255_(range);
        if (nearby == null) {
            var padded = m_7255_(cell.range).m_82400_(10);
            if (VSGameUtilsKt.isBlockInShipyard(level, pos)
                    || VSGameUtilsKt.getShipsIntersecting(level, padded).iterator().hasNext()) {
                super.m_26073_();
                return;
            }
            // Infected.TARGET_SELECTOR rejects Infected. The other selector accepts players
            // and entries on the whitelist, checked above. Keep all other potential targets.
            nearby = level.m_6443_(LivingEntity.class, padded, e -> e.getClass() != InfectedHuman.class);
            grid.put(cell, nearby);
        } else hits++;
        var candidates = new ArrayList<LivingEntity>(nearby.size());
        for (var candidate : nearby) {
            if (!candidate.m_213877_() && candidate.m_9236_() == level && candidate.m_20191_().m_82381_(box))
                candidates.add(candidate);
        }
        f_26050_ = level.m_45982_(candidates, f_26051_, f_26135_, f_26135_.m_20185_(),
                f_26135_.m_20188_(), f_26135_.m_20189_());
    }
}
