package cfa;

import java.util.Arrays;
import java.util.Random;

/** Compare the bucket queue with an independent relaxation solver on random maps. */
public final class FlowFieldTest {
    private static void check(boolean[] walk, int width, int goal, int range) {
        int[] expected = new int[walk.length];
        Arrays.fill(expected, -1);
        if (walk[goal]) expected[goal] = 0;
        boolean changed;
        do {
            changed = false;
            for (int p = 0; p < walk.length; p++) {
                if (!walk[p]) continue;
                for (int dx = -1; dx <= 1; dx++) for (int dz = -1; dz <= 1; dz++) {
                    if (dx == 0 && dz == 0) continue;
                    int q = p + dx + width * dz;
                    if (expected[q] < 0 || !walk[p + dx] || !walk[p + width * dz]) continue;
                    int candidate = expected[q] + (dx * dz == 0 ? 10 : 14);
                    if (candidate <= 10 * range && (expected[p] == -1 || candidate < expected[p])) {
                        expected[p] = candidate;
                        changed = true;
                    }
                }
            }
        } while (changed);
        FlowField field = new FlowField(walk, width, goal, range);
        int[] traffic = new int[walk.length];
        for (int p = 0; p < walk.length; p++) {
            if (field.cost(p) != expected[p]) throw new AssertionError("Distance at " + p);
            if (expected[p] <= 0) {
                if (field.step(p, traffic) != -1) throw new AssertionError("Invalid exit at " + p);
                continue;
            }
            int next = field.step(p, traffic);
            int dx = next % width - p % width, dz = next / width - p / width;
            if (Math.abs(dx) > 1 || Math.abs(dz) > 1 || !walk[p + dx] || !walk[p + dz * width]
                    || !walk[next] || expected[p] != expected[next] + (dx * dz == 0 ? 10 : 14))
                throw new AssertionError("Illegal step from " + p);
            traffic[next]++;
        }
    }

    public static void main(String[] args) {
        Random random = new Random(620305);
        for (int i = 0; i < 250; i++) {
            int width = 17 + 2 * (i % 8);
            boolean[] walk = new boolean[width * width];
            for (int z = 1; z < width - 1; z++) for (int x = 1; x < width - 1; x++)
                walk[z * width + x] = random.nextInt(10) >= i % 6;
            check(walk, width, walk.length / 2, i % 29 + 4);
        }
        boolean[] hall = new boolean[81];
        for (int p = 37; p <= 43; p++) hall[p] = p != 40;
        FlowField closed = new FlowField(hall, 9, 43, 8);
        hall[40] = true;
        FlowField open = new FlowField(hall, 9, 43, 8);
        if (closed.cost(37) != -1 || open.cost(37) != 60) throw new AssertionError("Gate");
        System.out.println("250 reference maps and gate transition passed");
    }
}
