package cfa;

import com.Harbinger.Spore.Sentities.BasicInfected.InfectedHuman;
import net.minecraft.server.level.ServerLevel;
import net.minecraft.world.entity.Entity;
import net.minecraft.world.level.entity.EntityTypeTest;

import java.util.ArrayList;
import java.util.IdentityHashMap;
import java.util.List;

/** Server-side push/cramming only. Never change pick boxes, world collisions or noPhysics. */
public final class SwarmCollisions {
    private static final EntityTypeTest<Entity, InfectedHuman> HUMANS =
            EntityTypeTest.m_156916_(InfectedHuman.class);
    private static final Object SOLO = new Object();
    private static final Object FOLLOWING = new Object();
    private static final IdentityHashMap<Entity, Object> membership = new IdentityHashMap<>();
    private static final IdentityHashMap<List<?>, Section> sections = new IdentityHashMap<>();
    private static int required;
    static long skipped, reused;

    private record Section(int revision, IdentityHashMap<Object, List<?>> remaining) {}

    static void begin(int minimum) {
        membership.clear();
        sections.clear();
        required = minimum;
    }

    private static Object intent(InfectedHuman mob) {
        if (mob.getClass() != InfectedHuman.class || !mob.m_6084_() || mob.m_21525_()
                || mob.m_20159_() || mob.m_20160_() || mob.m_21523_()) return SOLO;
        var target = mob.m_5448_();
        if (target != null) return target.m_6084_() && target.m_9236_() == mob.m_9236_() ? target : SOLO;
        var partner = mob.getFollowPartner();
        return partner != null && partner != mob && partner.m_6084_() && partner.m_9236_() == mob.m_9236_()
                && mob.m_20280_(partner) <= 16 ? FOLLOWING : SOLO;
    }

    // Sample during a push query. Stop as soon as the minimum group is present.
    // Both ends must qualify, even when only one end is in the dense part of the pack.
    private static Object group(InfectedHuman mob, ServerLevel level) {
        Object key = membership.get(mob);
        if (key != null) return key;
        Object goal = intent(mob);
        key = SOLO;
        if (goal != SOLO) {
            int needed = required - 1;
            var peers = new ArrayList<InfectedHuman>(needed);
            level.m_260826_(HUMANS, mob.m_20191_().m_82400_(4),
                    other -> other != mob && other.m_20280_(mob) <= 16 && intent(other) == goal,
                    peers, needed);
            if (peers.size() >= needed) key = goal;
        }
        membership.put(mob, key);
        return key;
    }

    // Dense packs can converge on a single block. Build the ordered complement of
    // a group once per section and tick. Never cache bounds or predicate results.
    public static List<?> candidates(List<?> all, int revision, Entity source) {
        if (required == 0 || all.size() < 48 || source.getClass() != InfectedHuman.class
                || !(source.m_9236_() instanceof ServerLevel level) || !level.m_7654_().m_18695_()) return all;
        Object key = group((InfectedHuman) source, level);
        if (key == SOLO) return all;
        Section section = sections.get(all);
        if (section == null || section.revision != revision) {
            section = new Section(revision, new IdentityHashMap<>(4));
            sections.put(all, section);
        }
        var view = section.remaining.get(key);
        if (view == null) {
            // Bound memory when a large number of different targets share a section.
            if (section.remaining.size() >= 4) return all;
            var others = new ArrayList<Entity>();
            for (Object value : all) {
                var entity = (Entity) value;
                if (entity.getClass() != InfectedHuman.class || entity.m_9236_() != level
                        || group((InfectedHuman) entity, level) != key) others.add(entity);
            }
            view = others;
            section.remaining.put(key, view);
        } else reused++;
        return view;
    }

    public static boolean skip(Entity source, Entity other) {
        if (required == 0 || source == other || source.getClass() != InfectedHuman.class
                || other.getClass() != InfectedHuman.class || !(source.m_9236_() instanceof ServerLevel level)
                || other.m_9236_() != level || !level.m_7654_().m_18695_()) return false;
        Object key = group((InfectedHuman) source, level);
        if (key == SOLO || key != group((InfectedHuman) other, level)) return false;
        skipped++;
        return true;
    }

    public static List<Entity> contacts(Entity source, List<Entity> entities) {
        if (required == 0 || entities.isEmpty() || source.getClass() != InfectedHuman.class
                || !(source.m_9236_() instanceof ServerLevel)) return entities;
        ArrayList<Entity> kept = null;
        for (int i = 0; i < entities.size(); i++) {
            Entity other = entities.get(i);
            if (skip(source, other)) {
                if (kept == null) kept = new ArrayList<>(entities.subList(0, i));
            } else if (kept != null) kept.add(other);
        }
        return kept == null ? entities : kept;
    }
}
