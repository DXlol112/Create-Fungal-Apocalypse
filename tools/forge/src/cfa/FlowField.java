package cfa;

import java.util.Arrays;

/**
 * Reverse Dijkstra over a flat walking surface. The perimeter is always blocked.
 * All coordinates are indices into a private snapshot, with no reference to a level.
 */
final class FlowField {
    static final int UNKNOWN = -1;
    private static final int[] DX = {1, -1, 0, 0, 1, 1, -1, -1};
    private static final int[] DZ = {0, 0, 1, -1, 1, -1, 1, -1};
    private final int width;
    private final int[] distance;
    private final byte[] exits;

    FlowField(boolean[] walk, int width, int goal, int range) {
        this.width = width;
        distance = new int[walk.length];
        Arrays.fill(distance, UNKNOWN);
        exits = new byte[walk.length];
        if (!walk[goal]) return;
        // Integer costs permit a bounded bucket queue. Diagonals require both shoulders.
        int[] head = new int[range * 10 + 1];
        Arrays.fill(head, -1);
        int[] link = new int[walk.length];
        int[] prev = new int[walk.length];
        head[0] = goal;
        link[goal] = prev[goal] = -1;
        distance[goal] = 0;
        for (int cost = 0; cost < head.length; cost++) {
            for (int p = head[cost]; p != -1; p = link[p]) {
                for (int d = 0; d < 8; d++) {
                    int next = cost + (d < 4 ? 10 : 14);
                    if (next >= head.length) continue;
                    int x = DX[d], z = DZ[d] * width;
                    int q = p - x - z;
                    if (!walk[q] || (d >= 4 && (!walk[p - x] || !walk[p - z]))) continue;
                    int old = distance[q];
                    if (old == next) {
                        exits[q] |= (byte) (1 << d);
                        continue;
                    }
                    if (old != UNKNOWN) {
                        if (old < next) continue;
                        if (prev[q] < 0) head[old] = link[q];
                        else link[prev[q]] = link[q];
                        if (link[q] >= 0) prev[link[q]] = prev[q];
                    }
                    distance[q] = next;
                    exits[q] = (byte) (1 << d);
                    link[q] = head[next];
                    if (head[next] >= 0) prev[head[next]] = q;
                    prev[q] = -1;
                    head[next] = q;
                }
            }
        }
    }

    int cost(int index) {
        return distance[index];
    }

    // Only break ties between equally short routes. Never push entities or adjust speed.
    int step(int index, int[] traffic) {
        int mask = exits[index] & 255;
        int best = UNKNOWN;
        while (mask != 0) {
            int dir = Integer.numberOfTrailingZeros(mask);
            int next = index + DX[dir] + DZ[dir] * width;
            if (best < 0 || traffic[next] < traffic[best]) best = next;
            mask &= mask - 1;
        }
        return best;
    }
}
