package cfa;

import com.mojang.brigadier.arguments.IntegerArgumentType;
import com.mojang.brigadier.arguments.StringArgumentType;
import com.mojang.brigadier.builder.ArgumentBuilder;
import com.mojang.brigadier.context.CommandContext;
import com.mojang.brigadier.builder.LiteralArgumentBuilder;
import com.mojang.logging.LogUtils;
import net.minecraft.commands.CommandSourceStack;
import net.minecraft.commands.Commands;
import net.minecraft.network.chat.Component;
import org.popcraft.chunky.GenerationTask;
import net.minecraftforge.common.MinecraftForge;
import net.minecraftforge.event.CommandEvent;
import net.minecraftforge.event.TickEvent;
import net.minecraftforge.event.server.ServerStartedEvent;
import net.minecraftforge.event.server.ServerStoppedEvent;
import org.popcraft.chunky.ChunkyProvider;
import org.popcraft.chunky.util.Input;

import java.io.IOException;
import java.nio.file.Files;
import java.nio.file.Path;
import java.util.concurrent.TimeUnit;

// Loaded only on dedicated servers with Chunky. CFA owns the overworld task only.
final class Pregeneration {
    private static final String WORLD = "minecraft:overworld";
    private static final Path MANUAL = Path.of("config/chunky/tasks/.cfa-paused");
    private static final Path HOLD = Path.of(".cfa-pregen-hold");
    private static final Path READY = Path.of(".cfa-pregen-ready");
    private static long resumeAfter;
    private static boolean resume, started, backup;
    private static GenerationTask pausedTask;

    static void register() {
        var bus = MinecraftForge.EVENT_BUS;
        bus.addListener(Pregeneration::tick);
        bus.addListener(Pregeneration::command);
        bus.addListener(Pregeneration::start);
        bus.addListener(Pregeneration::stop);
    }

    static boolean busy() {
        if (!started) return false;
        try {
            return backup || ChunkyProvider.get().getApi().isRunning(WORLD);
        } catch (IllegalStateException unavailable) {
            return true;
        }
    }

    private static void start(ServerStartedEvent event) {
        started = true;
        resume = !Files.exists(MANUAL);
        resumeAfter = System.nanoTime() + TimeUnit.SECONDS.toNanos(2);
    }

    private static void stop(ServerStoppedEvent event) {
        started = resume = backup = false;
        pausedTask = null;
    }

    private static void manual(boolean paused) throws IOException {
        if (paused) {
            Files.createDirectories(MANUAL.getParent());
            Files.writeString(MANUAL, "paused\n");
            pausedTask = ChunkyProvider.get().getGenerationTasks().get(WORLD);
        } else {
            Files.deleteIfExists(MANUAL);
            pausedTask = null;
        }
        resume = false;
    }

    // Remember direct operator commands as well as requests from the server manager.
    private static void command(CommandEvent event) {
        var parse = event.getParseResults();
        if (!started || !parse.getContext().getSource().m_6761_(2)) return;
        String line = parse.getReader().getString().strip();
        if ((backup || Hibernation.sleeping())
                && line.matches("/?(?:chunky:)?chunky\\s+(?:start|continue|confirm)(?:\\s+.*)?")) {
            parse.getContext().getSource().m_81352_(Component.m_237113_(
                    backup ? "Chunky paused for backup" : "Disable CFA hibernation before starting Chunky"));
            event.setCanceled(true);
            return;
        }
        try {
            if (line.matches("/?chunky pause( minecraft:overworld)?")) manual(true);
            // A direct start may still need /chunky confirm. Only a new
            // running overworld task can clear a manual pause (see tick).
        } catch (IOException e) {
            LogUtils.getLogger().error("Cannot store Chunky pause", e);
        }
    }

    private static boolean hold(String request) {
        if (!request.matches("[0-9]+ [0-9a-f]{32}")) return false;
        try {
            return ProcessHandle.of(Long.parseLong(request.split(" ")[0])).map(ProcessHandle::isAlive).orElse(false);
        } catch (IllegalArgumentException ex) {
            return false;
        }
    }

    private static void acknowledge(String request) throws IOException {
        if (Files.isRegularFile(READY) && request.equals(Files.readString(READY))) return;
        // A previous tick may have replied just after the worker removed a stale marker.
        Path pending = READY.resolveSibling(".cfa-pregen-ready.tmp");
        Files.writeString(pending, request);
        Files.move(pending, READY, java.nio.file.StandardCopyOption.ATOMIC_MOVE,
                java.nio.file.StandardCopyOption.REPLACE_EXISTING);
    }

    private static void tick(TickEvent.ServerTickEvent event) {
        var server = event.getServer();
        if (!started || event.phase != TickEvent.Phase.END || server.m_129921_() % 10 != 0) return;
        if (server.m_7416_() > 0) resumeAfter = System.nanoTime() + TimeUnit.SECONDS.toNanos(60);
        maintain(false);
    }

    static void maintain(boolean sleeping) {
        if (!started) return;
        try {
            String request = Files.isRegularFile(HOLD) ? Files.readString(HOLD).strip() : "";
            backup = hold(request);
            long now = System.nanoTime();
            var chunky = ChunkyProvider.get();
            var api = chunky.getApi();
            var current = chunky.getGenerationTasks().get(WORLD);
            if (current != pausedTask) {
                if (current != null && Files.exists(MANUAL)) manual(false);
                pausedTask = null;
            }
            if (sleeping || backup || now < resumeAfter) {
                if (current != null) {
                    if (api.pauseTask(WORLD) && !Files.exists(MANUAL)) resume = true;
                } else if (backup) {
                    // Acknowledge only after Chunky has stopped and persisted its task.
                    acknowledge(request);
                }
            } else if (resume) {
                if (current == null && !Files.exists(MANUAL)) api.continueTask(WORLD);
                resume = false;
            }
        } catch (IOException | IllegalStateException error) {
            LogUtils.getLogger().warn("Chunky state unavailable", error);
        }
    }

    static LiteralArgumentBuilder<CommandSourceStack> commands() {
        var command = Commands.m_82127_("pregen");
        for (String action : new String[]{"pause", "continue", "cancel", "status"})
            command.then(withRequest(Commands.m_82127_(action), action));
        return command.then(Commands.m_82127_("start").then(withRequest(
                Commands.m_82129_("radius", IntegerArgumentType.integer(1, 29999984)), "start")));
    }

    private static ArgumentBuilder<CommandSourceStack, ?> withRequest(
            ArgumentBuilder<CommandSourceStack, ?> command, String action) {
        return command.executes(c -> execute(c, action, ""))
                .then(Commands.m_82129_("request", StringArgumentType.word())
                        .executes(c -> execute(c, action, StringArgumentType.getString(c, "request") + " ")));
    }

    private static int execute(CommandContext<CommandSourceStack> context, String action, String request) {
        var source = context.getSource();
        int radius = action.equals("start") ? IntegerArgumentType.getInteger(context, "radius") : 0;
        try {
            var chunky = ChunkyProvider.get();
            var api = chunky.getApi();
            var world = Input.tryWorld(chunky, WORLD).orElseThrow();
            var saved = chunky.getTaskLoader().loadTask(world).filter(t -> !t.isCancelled());
            boolean running = api.isRunning(WORLD);
            var task = running ? chunky.getGenerationTasks().get(WORLD) : saved.orElse(null);
            switch (action) {
                case "pause" -> {
                    manual(true);
                    if (running) api.pauseTask(WORLD);
                }
                case "cancel" -> {
                    manual(true);
                    if (running) api.cancelTask(WORLD);
                    else if (saved.isPresent()) chunky.getTaskLoader().cancelTask(world);
                }
                case "start", "continue" -> {
                    if (Hibernation.sleeping())
                        return reply(source, request, false, "Disable CFA hibernation before starting Chunky");
                    if (running) return reply(source, request, false, "Task already running");
                    if (source.m_81377_().m_7416_() > 0 || backup || System.nanoTime() < resumeAfter)
                        return reply(source, request, false, "Waiting for empty server, cooldown or backup");
                    if (radius > 0 && saved.isPresent())
                        return reply(source, request, false, "Task saved. Continue or cancel it first");
                    boolean ok = radius > 0 ? api.startTask(WORLD, "circle", 0, 0, radius, radius, "region")
                            : api.continueTask(WORLD);
                    if (!ok) return reply(source, request, false, "No available task");
                    manual(false);
                }
                default -> {
                    String state = running ? "running" : task == null ? "idle" :
                            Files.exists(MANUAL) ? "paused" : "waiting";
                    return reply(source, request, true, state + ", chunks=" + (task == null ? 0 : task.getCount())
                            + ", backup=" + backup + ", " + Hibernation.status());
                }
            }
            return reply(source, request, true, action);
        } catch (IOException | RuntimeException error) {
            return reply(source, request, false, error.toString());
        }
    }

    private static int reply(CommandSourceStack source, String request, boolean ok, String result) {
        String line = "[CFA pregen] " + request + (ok ? "OK " : "ERROR ") + result;
        source.m_288197_(() -> Component.m_237113_(line), false);
        return ok ? 1 : 0;
    }
}
