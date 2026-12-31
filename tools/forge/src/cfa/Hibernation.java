package cfa;

import com.mojang.logging.LogUtils;
import net.minecraft.server.dedicated.DedicatedServer;
import net.minecraft.server.level.DistanceManager;
import net.minecraft.server.level.ServerLevel;
import net.minecraft.world.entity.Entity;
import net.minecraft.world.level.chunk.storage.IOWorker;
import net.minecraft.world.level.entity.EntityPersistentStorage;
import net.minecraft.world.level.entity.PersistentEntitySectionManager;
import net.minecraftforge.common.ForgeConfigSpec;
import net.minecraftforge.fml.ModList;
import net.minecraftforge.fml.config.ModConfig;
import net.minecraftforge.fml.javafmlmod.FMLJavaModLoadingContext;
import org.valkyrienskies.mod.common.IShipObjectWorldServerProvider;

import java.util.concurrent.TimeUnit;

public final class Hibernation {
    public interface Cache { DistanceManager cfa$distance(); }
    public interface Tickets {
        void cfa$suspend();
        void cfa$resume();
    }
    public interface LevelAccess { PersistentEntitySectionManager<Entity> cfa$manager(); }
    public interface StorageAccess { EntityPersistentStorage<?> cfa$storage(); }
    public interface WorkerAccess { IOWorker cfa$worker(); }

    private static ForgeConfigSpec.BooleanValue enabled;
    private static ForgeConfigSpec.BooleanValue shutdown;
    private static ForgeConfigSpec.IntValue seconds;
    private static boolean asleep, drained;
    private static boolean resumePhysics;
    private static long since;
    private static int cycle;

    static void register(FMLJavaModLoadingContext context) {
        var builder = new ForgeConfigSpec.Builder();
        enabled = builder.comment("Пустой сервер выгружает чанки и ждёт игроков. Для предгенерации Chunky задайте false.")
                .define("enabled", true);
        shutdown = builder.comment("При false сервер ждёт игроков без ограничения времени.")
                .define("shutdownWhenEmpty", true);
        seconds = builder.comment("Секунды до штатной остановки. Вход игрока сбрасывает таймер.")
                .defineInRange("shutdownSeconds", 3600, 1, Integer.MAX_VALUE);
        context.registerConfig(ModConfig.Type.SERVER, builder.build(), "cfa-hibernation.toml");
    }

    static PersistentEntitySectionManager<Entity> manager(ServerLevel level) {
        return ((LevelAccess) level).cfa$manager();
    }

    static IOWorker entities(ServerLevel level) {
        return ((WorkerAccess) ((StorageAccess) manager(level)).cfa$storage()).cfa$worker();
    }

    private static Tickets tickets(ServerLevel level) {
        return (Tickets) ((Cache) level.m_7726_()).cfa$distance();
    }

    static String status() {
        return "hibernation=" + (!asleep ? "awake" : drained ? "sleeping" : "unloading");
    }

    static boolean sleeping() {
        return asleep;
    }

    private static void sleep(DedicatedServer server) {
        asleep = true;
        drained = false;
        cycle = 0;
        since = System.nanoTime();
        // VS produces physics frames on its own thread even when game ticks stop.
        var physics = ((IShipObjectWorldServerProvider) server).getVsPipeline();
        resumePhysics = physics != null && physics.getArePhysicsRunning();
        if (resumePhysics) physics.setArePhysicsRunning(false);
        for (var level : server.m_129785_()) CalamityChunks.sleep(level);
        server.m_195514_(true, true, false);
        LogUtils.getLogger().info("CFA hibernation started, shutdown={} seconds={}", shutdown.get(), seconds.get());
    }

    private static void maintain(DedicatedServer server) {
        // Check backup requests at the start of each ten-cycle period, unload at the end.
        if (cycle == 0 && ModList.get().isLoaded("chunky")) Pregeneration.maintain();
        cycle = (cycle + 1) % 10;
        if (drained && cycle != 0) return;

        int chunks = 0;
        for (var level : server.m_129785_()) {
            var cache = level.m_7726_();
            tickets(level).cfa$suspend();
            // Process pending unloads and entity IO without running a world tick.
            cache.m_201698_(() -> true, false);
            manager(level).m_157506_();
            chunks += cache.m_8482_();
        }
        if (!drained && chunks == 0) LogUtils.getLogger().info("CFA hibernation drained all dimensions");
        drained = chunks == 0;
    }

    private static void wake(DedicatedServer server) {
        if (!asleep) return;
        for (var level : server.m_129785_()) tickets(level).cfa$resume();
        if (resumePhysics) ((IShipObjectWorldServerProvider) server).getVsPipeline().setArePhysicsRunning(true);
        asleep = false;
        LogUtils.getLogger().info("CFA hibernation ended");
    }

    public static boolean idle(DedicatedServer server) {
        if (server.m_7416_() != 0 || !enabled.get()) {
            wake(server);
            return false;
        }
        if (!asleep) sleep(server);
        // Keep login negotiation, status pings, console stop and the backup handshake responsive.
        server.m_129919_().m_9721_();
        server.m_139665_();
        if (server.m_7416_() != 0) {
            wake(server);
            return true;
        }
        maintain(server);
        if (shutdown.get() && System.nanoTime() - since >= TimeUnit.SECONDS.toNanos(seconds.get())) {
            LogUtils.getLogger().info("CFA empty server timeout, stopping");
            server.m_7570_(false);
        }
        return true;
    }
}
