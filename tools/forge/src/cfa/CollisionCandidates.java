package cfa;

import net.minecraft.world.entity.Entity;
import net.minecraft.world.phys.AABB;

import java.util.ConcurrentModificationException;
import java.util.Iterator;
import java.util.List;
import java.util.NoSuchElementException;

/** Preserve section order and read live bounds. No cross-tick collision cache. */
public final class CollisionCandidates implements Iterator<Entity> {
    private final List<?> entities;
    private final int size;
    private final AABB area;
    private final Entity source;
    private int index;
    private Entity next;
    static long scans;

    public CollisionCandidates(List<?> entities, AABB area, Entity source) {
        this.entities = entities;
        this.source = source;
        this.size = entities.size();
        this.area = area;
        scans++;
    }

    @Override
    public boolean hasNext() {
        if (next != null) return true;
        if (entities.size() != size) throw new ConcurrentModificationException();
        while (index < size) {
            var entity = (Entity) entities.get(index++);
            if (entity.m_20191_().m_82381_(area) && !SwarmCollisions.skip(source, entity)) {
                next = entity;
                return true;
            }
        }
        return false;
    }

    @Override
    public Entity next() {
        if (!hasNext()) throw new NoSuchElementException();
        var result = next;
        next = null;
        return result;
    }
}
