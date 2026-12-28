package cfa;

import com.google.gson.JsonParser;
import net.minecraft.resources.ResourceLocation;
import net.minecraft.world.entity.Entity;
import net.minecraft.world.entity.EntityType;
import net.minecraft.world.level.Level;
import net.minecraft.core.BlockPos;
import net.minecraft.world.level.block.Block;
import net.minecraftforge.fml.event.config.ModConfigEvent;
import java.util.Set;
import java.util.HashSet;
import net.minecraft.world.entity.Mob;
import net.minecraft.world.entity.ai.attributes.AttributeModifier;
import net.minecraft.world.entity.ai.attributes.Attributes;
import net.minecraft.world.level.block.state.BlockState;
import net.minecraftforge.common.ForgeConfigSpec;
import net.minecraftforge.common.MinecraftForge;
import net.minecraftforge.event.entity.EntityJoinLevelEvent;
import net.minecraftforge.event.level.ExplosionEvent;
import net.minecraftforge.eventbus.api.EventPriority;
import net.minecraftforge.fml.config.ModConfig;
import net.minecraftforge.fml.javafmlmod.FMLJavaModLoadingContext;
import net.minecraftforge.registries.ForgeRegistries;

import java.io.InputStreamReader;
import java.nio.charset.StandardCharsets;
import java.util.HashMap;
import java.util.List;
import java.util.Map;
import java.util.UUID;

public final class SporeCombat {
    private static final UUID FOLLOW_MODIFIER = UUID.fromString("eb274bb9-fdd6-4bab-91ca-5ac98e70046d");
    private static final Map<ResourceLocation, Map<String, ForgeConfigSpec.DoubleValue>> MOBS = new HashMap<>();
    private static final Map<String, ForgeConfigSpec.ConfigValue<List<? extends String>>> BLOCKS = new HashMap<>();
    private static ForgeConfigSpec spec;

    static void register(FMLJavaModLoadingContext context) throws Exception {
        var builder = new ForgeConfigSpec.Builder();
        builder.push("block_protection");
        for (String kind : List.of("explosions", "spore_breaking", "spore_collapse", "spore_infection")) {
            BLOCKS.put(kind, builder.defineListAllowEmpty(List.of(kind), List::of,
                    v -> v instanceof String s && s.contains(":") && ResourceLocation.m_135820_(s) != null));
        }
        builder.pop().push("mobs");
        try (var input = SporeCombat.class.getResourceAsStream("/cfa/spore-defaults.json");
             var reader = new InputStreamReader(input, StandardCharsets.UTF_8)) {
            var schema = JsonParser.parseReader(reader).getAsJsonObject();
            var comments = schema.getAsJsonObject("comments");
            for (var entry : schema.getAsJsonObject("mobs").entrySet()) {
                var fields = new HashMap<String, ForgeConfigSpec.DoubleValue>();
                MOBS.put(new ResourceLocation(entry.getKey()), fields);
                builder.push(entry.getKey());
                for (var field : entry.getValue().getAsJsonObject().entrySet()) {
                    double original = field.getValue().getAsDouble();
                    builder.comment(comments.get(field.getKey()).getAsString());
                    fields.put(field.getKey(), builder.defineInRange(field.getKey(), original,
                            original < 0 ? -1.0 : 0.0, Double.MAX_VALUE));
                }
                builder.pop();
            }
        }
        spec = builder.pop().build();
        context.registerConfig(ModConfig.Type.SERVER, spec, "cfa-spore-combat.toml");
        context.getModEventBus().addListener(SporeCombat::configChanged);
        MinecraftForge.EVENT_BUS.addListener(SporeCombat::onEntityJoin);
        MinecraftForge.EVENT_BUS.addListener(EventPriority.LOWEST, SporeCombat::onExplosion);
    }

    private record Range(double value, double squared) {}
    private record Settings(Map<String, Range> overrides, double minSquared, double maxSquared) {}
    private record Cache(Map<EntityType<?>, Settings> mobs, Map<String, Set<Block>> blocks) {}
    private static final Cache EMPTY = new Cache(Map.of(), Map.of());
    private static volatile Cache cache = EMPTY;

    private static void configChanged(ModConfigEvent event) {
        if (event.getConfig().getSpec() != spec) return;
        if (event instanceof ModConfigEvent.Unloading) {
            cache = EMPTY;
            return;
        }
        var mobs = new HashMap<EntityType<?>, Settings>();
        MOBS.forEach((id, fields) -> {
            if (!ForgeRegistries.ENTITY_TYPES.containsKey(id)) return;
            var overrides = new HashMap<String, Range>();
            fields.forEach((name, setting) -> {
                Double value = setting.get();
                // Unchanged values must keep Spore's variant-dependent calculations.
                if (value >= 0 && !value.equals(setting.getDefault()))
                    overrides.put(name, new Range(value, value * value));
            });
            var max = fields.get("ranged_max");
            var min = fields.get("ranged_min");
            double upper = max == null || max.get() < 0 ? Double.POSITIVE_INFINITY : max.get() * max.get();
            double lower = max != null && min != null && min.getDefault() == 0.0 ? min.get() * min.get() : 0;
            if (!overrides.isEmpty() || lower > 0 || Double.isFinite(upper))
                mobs.put(ForgeRegistries.ENTITY_TYPES.getValue(id), new Settings(Map.copyOf(overrides), lower, upper));
        });
        var blocks = new HashMap<String, Set<Block>>();
        BLOCKS.forEach((name, setting) -> {
            var set = new HashSet<Block>();
            for (String value : setting.get()) {
                var id = ResourceLocation.m_135820_(value);
                if (id != null && ForgeRegistries.BLOCKS.containsKey(id)) set.add(ForgeRegistries.BLOCKS.getValue(id));
            }
            if (!set.isEmpty()) blocks.put(name, Set.copyOf(set));
        });
        cache = new Cache(Map.copyOf(mobs), Map.copyOf(blocks));
    }

    private static Range field(Entity entity, String key) {
        var settings = cache.mobs.get(entity.m_6095_());
        return settings == null || entity.m_9236_().f_46443_ ? null : settings.overrides.get(key);
    }

    public static double distance(Entity entity, String key, double original) {
        var range = field(entity, key);
        return range == null ? original : range.value;
    }

    public static double squared(Entity entity, String key, double original) {
        var range = field(entity, key);
        return range == null ? original : range.squared;
    }

    public static boolean canStart(Mob mob) {
        var settings = cache.mobs.get(mob.m_6095_());
        if (settings == null || mob.m_9236_().f_46443_ || mob.m_5448_() == null) return true;
        double distance = mob.m_20280_(mob.m_5448_());
        return distance >= settings.minSquared && distance <= settings.maxSquared;
    }

    private static void onEntityJoin(EntityJoinLevelEvent event) {
        if (!(event.getEntity() instanceof Mob mob) || event.getLevel().f_46443_) return;
        var setting = field(mob, "follow_range");
        if (setting == null) return;
        var attr = mob.m_21051_(Attributes.f_22277_);
        if (attr == null) return;
        attr.m_22120_(FOLLOW_MODIFIER);
        attr.m_22118_(new AttributeModifier(FOLLOW_MODIFIER, "CFA follow range",
                setting.value - attr.m_22115_(), AttributeModifier.Operation.ADDITION));
    }

    public static boolean protects(String kind, BlockState state) {
        var blocks = cache.blocks.get(kind);
        return blocks != null && blocks.contains(state.m_60734_());
    }

    public static boolean protects(String kind, Level level, BlockPos pos) {
        var blocks = cache.blocks.get(kind);
        return blocks != null && (!level.m_46805_(pos) || blocks.contains(level.m_8055_(pos).m_60734_()));
    }

    private static void onExplosion(ExplosionEvent.Detonate event) {
        var blocks = cache.blocks.get("explosions");
        if (event.getLevel().f_46443_ || blocks == null) return;
        event.getAffectedBlocks().removeIf(pos -> blocks.contains(event.getLevel().m_8055_(pos).m_60734_()));
    }
}
