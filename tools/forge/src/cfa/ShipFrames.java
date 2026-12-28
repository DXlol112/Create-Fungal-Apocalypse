package cfa;

import com.google.common.collect.Iterators;
import it.unimi.dsi.fastutil.longs.LongOpenHashSet;

import java.util.Iterator;
import java.util.Map;
import java.util.Set;
import java.util.concurrent.atomic.LongAdder;

/** Negative lookup cache with a lifetime of exactly one server-side VS queue drain. */
public final class ShipFrames {
    private static final LongAdder skipped = new LongAdder();
    private final LongOpenHashSet absent = new LongOpenHashSet();

    public void begin() {
        absent.clear();
    }

    public void missing(long id) {
        absent.add(id);
    }

    public Iterator<?> entries(Set<?> updates) {
        if (absent.isEmpty()) return updates.iterator();
        return Iterators.filter(updates.iterator(), update -> {
            if (update instanceof Map.Entry<?, ?> entry && entry.getKey() instanceof Long id
                    && absent.contains(id.longValue())) {
                skipped.increment();
                return false;
            }
            return true;
        });
    }

    static long skipped() {
        return skipped.sum();
    }
}
