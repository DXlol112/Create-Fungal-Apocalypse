package cfa;

import com.Harbinger.Spore.Core.SConfig;
import net.minecraft.core.BlockPos;
import net.minecraft.resources.ResourceLocation;
import net.minecraft.server.level.ServerLevel;
import net.minecraft.world.level.Level;
import net.minecraft.world.level.block.Block;
import net.minecraft.world.level.block.state.BlockState;
import net.minecraftforge.registries.ForgeRegistries;

import java.util.ArrayList;
import java.util.IdentityHashMap;
import java.util.List;
import java.util.Map;

/** Server-thread index of Spore 2.2.0j FoliageSpread.convertBlocks rules. */
public final class InfectionTable {
    private static List<? extends String> source;
    private static Map<Block, List<BlockState>> rules;
    private static int checks, last, peak;
    private static long changed;

    private static Map<Block, List<BlockState>> compile(List<? extends String> rows) {
        var index = new IdentityHashMap<Block, List<BlockState>>();
        for (String row : rows) {
            String[] ids = row.split("\\|");
            if (ids.length != 2) return null;
            var from = ResourceLocation.m_135820_(ids[0]);
            var to = ResourceLocation.m_135820_(ids[1]);
            if (from == null || to == null) return null;
            // Optional compatibility entries can resolve to the default block (air).
            if (!ForgeRegistries.BLOCKS.containsKey(from) || !ForgeRegistries.BLOCKS.containsKey(to)) continue;
            var block = ForgeRegistries.BLOCKS.getValue(from);
            var target = ForgeRegistries.BLOCKS.getValue(to);
            // Preserve order and repeated source blocks, just like Spore.
            if (block != null && target != null)
                index.computeIfAbsent(block, key -> new ArrayList<>()).add(target.m_49966_());
        }
        return index;
    }

    public static boolean convert(BlockState state, Level level, BlockPos pos) {
        if (!(level instanceof ServerLevel server) || !server.m_7654_().m_18695_()) return false;
        checks++;
        var rows = SConfig.DATAGEN.block_infection.get();
        // Forge replaces its cached list on config reload. Delegate unknown formats to Spore.
        if (source != rows) {
            rules = compile(rows);
            source = rows;
        }
        if (rules == null) return false;
        var replacements = rules.get(state.m_60734_());
        if (replacements == null) return true;
        if (!server.m_46805_(pos)) return false;
        for (BlockState target : replacements)
            if (level.m_7731_(pos, target, 3)) changed++;
        return true;
    }

    static void endTick() {
        last = checks;
        peak = Math.max(peak, checks);
        checks = 0;
    }

    static String status() {
        return "infection table checks/tick=" + last + ", peak=" + peak + ", changes=" + changed;
    }

    static void reset() {
        source = null;
        rules = null;
        checks = last = peak = 0;
        changed = 0;
    }
}
