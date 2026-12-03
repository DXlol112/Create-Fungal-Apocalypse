package cfa;

import com.google.gson.JsonObject;
import com.google.gson.JsonParser;
import dev.ftb.mods.ftbquests.quest.ServerQuestFile;
import dev.ftb.mods.ftbquests.quest.reward.ItemReward;
import dev.ftb.mods.ftbquests.quest.task.ItemTask;
import net.minecraft.world.item.ItemStack;
import net.minecraft.core.registries.Registries;
import net.minecraft.resources.ResourceLocation;
import net.minecraftforge.event.server.ServerStartedEvent;
import net.minecraftforge.eventbus.api.EventPriority;
import net.minecraftforge.eventbus.api.SubscribeEvent;
import net.minecraftforge.fml.common.Mod;
import net.minecraftforge.fml.loading.FMLPaths;
import net.minecraftforge.registries.ForgeRegistries;
import java.io.IOException;
import java.nio.file.Files;
import java.util.HashSet;
import java.util.Locale;
import java.util.Set;

@Mod.EventBusSubscriber(modid = "cfa_validator")
public final class QuestGuard {
    private static String hex(long id) {
        return String.format(Locale.ROOT, "%016X", id);
    }

    private static void verifyItem(long id, ItemStack stack, JsonObject expected, Set<String> seen) {
        String key = hex(id);
        var item = ForgeRegistries.ITEMS.getKey(stack.m_41720_());
        if (stack.m_41619_() || item == null || !expected.has(key)
                || !item.toString().equals(expected.get(key).getAsString())) {
            throw new IllegalStateException("FTB item mismatch for " + key + ": " + item);
        }
        seen.add(key);
    }

    @SubscribeEvent(priority = EventPriority.LOWEST)
    public static void verify(ServerStartedEvent event) throws IOException {
        var root = FMLPaths.GAMEDIR.get();
        var log = root.resolve("logs/cfa-quest-validation.log");
        try {
            var report = JsonParser.parseString(Files.readString(
                    root.resolve("config/cfa/quest-validation.json"))).getAsJsonObject();
            var server = event.getServer();
            var registries = server.m_206579_();
            var targets = report.getAsJsonObject("targets");
            var structures = registries.m_175515_(Registries.f_256944_);
            targets.getAsJsonArray("structure").forEach(s -> {
                if (!structures.m_7804_(new ResourceLocation(s.getAsString())))
                    throw new IllegalStateException("Missing structure " + s);
            });
            targets.getAsJsonArray("dimension").forEach(d -> {
                if (server.m_129784_().stream().noneMatch(k -> k.m_135782_().toString().equals(d.getAsString())))
                    throw new IllegalStateException("Missing dimension " + d);
            });
            targets.getAsJsonArray("kill").forEach(e -> {
                if (!ForgeRegistries.ENTITY_TYPES.containsKey(new ResourceLocation(e.getAsString())))
                    throw new IllegalStateException("Missing entity " + e);
            });
            var outputs = new HashSet<String>();
            for (var recipe : server.m_129894_().m_44051_()) {
                var result = recipe.m_8043_(registries);
                var id = ForgeRegistries.ITEMS.getKey(result.m_41720_());
                if (id != null) outputs.add(id.toString());
            }
            report.getAsJsonArray("recipe_outputs").forEach(r -> {
                if (!outputs.contains(r.getAsString())) throw new IllegalStateException("Missing recipe output " + r);
            });
            var book = ServerQuestFile.INSTANCE;
            if (book == null || book.getAllChapters().size() != report.get("chapters").getAsInt())
                throw new IllegalStateException("FTB Quests chapter count mismatch");
            var pending = new HashSet<String>();
            report.getAsJsonArray("quest_ids").forEach(id -> pending.add(id.getAsString()));
            var expected = report.getAsJsonObject("item_ids");
            var seen = new HashSet<String>();
            book.forAllQuests(q -> {
                if (!pending.remove(hex(q.id))) throw new IllegalStateException("Unexpected FTB quest " + hex(q.id));
                q.getTasks().forEach(t -> {
                    if (t instanceof ItemTask it) verifyItem(t.id, it.getItemStack(), expected, seen);
                });
                q.getRewards().forEach(r -> {
                    if (r instanceof ItemReward it) verifyItem(r.id, it.getItem(), expected, seen);
                });
            });
            if (!pending.isEmpty() || seen.size() != expected.size())
                throw new IllegalStateException("Missing loaded FTB quests or items: " + pending);
            Files.writeString(log, "OK: " + report.get("quests") + " loaded quests, " + seen.size() + " item references\n");
        } catch (Exception failure) {
            Files.writeString(log, failure.toString() + "\n");
            event.getServer().m_7570_(false);
            com.mojang.logging.LogUtils.getLogger().error("CFA Quest Validator requested server shutdown", failure);
        }
    }
}
