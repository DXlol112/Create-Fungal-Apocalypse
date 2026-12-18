package cfa;

import java.util.HashMap;
import java.util.HashSet;
import java.util.Set;
import kotlin.jvm.functions.Function1;
import net.minecraft.core.BlockPos;
import net.minecraft.server.level.ServerLevel;
import net.minecraft.world.level.Level;
import net.minecraft.world.phys.AABB;
import net.minecraftforge.fml.event.lifecycle.FMLCommonSetupEvent;
import net.shao.valkyrien_space_war.event.ServerEvent;
import net.shao.valkyrien_space_war.function.vs.inducer.BlockEntityShipForcesInducer;
import net.shao.valkyrien_space_war.function.vs.inducer.GlobalShipForcesInducer;
import net.shao.valkyrien_space_war.function.vs.inducer.LookupShipsForceInducer;
import net.shao.valkyrien_space_war.function.schematic.ICopyableBE;
import net.shao.valkyrien_space_war.function.schematic.VsswSchematic;
import org.joml.Matrix3dc;
import org.joml.Quaterniond;
import org.joml.Quaterniondc;
import org.joml.Vector3d;
import org.joml.Vector3dc;
import org.joml.Vector3i;
import org.valkyrienskies.core.api.ships.LoadedServerShip;
import org.valkyrienskies.core.api.ships.PhysShip;
import org.valkyrienskies.core.api.ships.ServerShip;
import org.valkyrienskies.core.api.ships.ShipPhysicsListener;
import org.valkyrienskies.core.api.world.PhysLevel;
import org.valkyrienskies.core.impl.game.ShipTeleportDataImpl;
import org.valkyrienskies.core.internal.joints.VSJoint;
import org.valkyrienskies.core.util.datastructures.DenseBlockPosSet;
import org.valkyrienskies.mod.api.ValkyrienSkies;
import org.valkyrienskies.mod.common.VSGameUtilsKt;
import org.valkyrienskies.mod.common.ValkyrienSkiesMod;
import org.valkyrienskies.mod.common.assembly.ShipAssembler;
import org.valkyrienskies.mod.common.util.GameToPhysicsAdapter;

// Entry points for the VS 2.3 calls in Space War 0.6.18, linked by vssw_camera.js.
public final class SpaceWar {
    private SpaceWar() {}

    public static ServerShip createNewShipWithBlocks(BlockPos center, DenseBlockPosSet blocks, ServerLevel level) {
        var positions = new HashSet<BlockPos>();
        blocks.forEach(p -> positions.add(new BlockPos(p.x(), p.y(), p.z())));
        return ShipAssembler.assembleToShip(level, positions, 1.0);
    }

    // VS 2.4 centers a ship on all three axes. Paste directly into its claim,
    // keeping the world at the destination intact. Restore links only once
    // every original ship id has a new ship and bounding box.
    public static void loadBlueprint(ServerLevel level, VsswSchematic schematic, BlockPos center, Quaterniond rotation) {
        var world = VSGameUtilsKt.getShipObjectWorld(level);
        var origin = new Vector3i(center.m_123341_(), center.m_123342_(), center.m_123343_());
        var ships = new HashMap<Long, ServerShip>();
        var boxes = new HashMap<Long, AABB>();
        var offsets = new HashMap<Long, BlockPos>();
        schematic.getStructures().forEach((id, structure) -> {
            var ship = world.createNewShipAtBlock(origin, false, 1, VSGameUtilsKt.getDimensionId(level));
            ship.setStatic(true);
            var anchor = ship.getTransform().getPositionInShip();
            var box = structure.getBoundingBox();
            var offset = BlockPos.m_274561_(anchor.x(), anchor.y(), anchor.z()).m_121996_(box.m_162394_());
            var min = new BlockPos(box.m_162395_(), box.m_162396_(), box.m_162398_()).m_121955_(offset);
            var max = new BlockPos(box.m_162399_(), box.m_162400_(), box.m_162401_()).m_121955_(offset);
            ships.put(id, ship);
            boxes.put(id, new AABB(min, max));
            offsets.put(id, offset);
            structure.getBlockStates().forEach((pos, state) -> {
                if (!state.m_60795_()) level.m_7731_(pos.m_121955_(offset), state, 2);
            });
        });
        schematic.getStructures().forEach((id, structure) -> {
            structure.getBlockEntities().forEach((pos, data) -> {
                var dest = pos.m_121955_(offsets.get(id));
                var entity = level.m_7702_(dest);
                if (entity == null) return;
                var tag = data.m_6426_();
                tag.m_128405_("x", dest.m_123341_());
                tag.m_128405_("y", dest.m_123342_());
                tag.m_128405_("z", dest.m_123343_());
                var state = entity.m_58900_();
                if (entity instanceof ICopyableBE copy) copy.onPaste(level, ships, boxes, dest, state, tag);
                entity.m_142466_(tag);
                entity.m_6596_();
                level.m_7260_(dest, state, state, 3);
            });
            var ship = ships.get(id);
            boolean main = id == schematic.getMainShipId();
            ServerEvent.addOnServerTickListener(main ? 2 : 1, () -> {
                if (main) world.teleportShip(ship, new ShipTeleportDataImpl(new Vector3d(origin), rotation,
                        new Vector3d(), new Vector3d(), null, null, null));
                ship.setStatic(false);
            });
        });
    }

    public static GameToPhysicsAdapter physics(Level level) {
        return ValkyrienSkiesMod.getOrCreateGTPA(VSGameUtilsKt.getDimensionId(level));
    }

    public static Set<Integer> getShipConstraintsID(Level level, long id) {
        var ids = physics(level).getJointsFromShip(id);
        return ids == null ? Set.of() : ids;
    }

    public static Link getConstraintsByID(Level level, int id) {
        var joint = physics(level).getJointById(id);
        // Ground has no ship to copy or delete.
        return joint == null || joint.getShipId0() == null || joint.getShipId1() == null ? null : new Link(joint);
    }

    public record Link(VSJoint joint) {
        public long getShipId0() { return joint.getShipId0(); }
        public long getShipId1() { return joint.getShipId1(); }
        public Vector3dc getLocalPos0() { return joint.getPose0().getPos(); }
        public Vector3dc getLocalPos1() { return joint.getPose1().getPos(); }
    }

    public static Motion motion(PhysShip ship) { return new Motion(ship); }

    public record Motion(PhysShip ship) {
        public Vector3dc getPos() { return ship.getTransform().getPositionInWorld(); }
        public Quaterniondc getRot() { return ship.getTransform().getShipToWorldRotation(); }
        public Vector3dc getOmega() { return ship.getAngularVelocity(); }
        public Vector3dc getVel() { return ship.getVelocity(); }
        public double getShipMass() { return ship.getMass(); }
        public Matrix3dc getMomentOfInertiaTensor() { return ship.getMomentOfInertia(); }
    }

    // The block entities restore these listeners on load. They contain live
    // references to the level and must not be serialized with the ship.
    static void setup(FMLCommonSetupEvent event) {
        event.enqueueWork(() -> {
            var api = ValkyrienSkies.api();
            for (var type : java.util.List.of(BlockEntityShipForcesInducer.class,
                    GlobalShipForcesInducer.class, LookupShipsForceInducer.class))
                api.registerAttachment(api.newAttachmentRegistrationBuilder(type).useTransientSerializer().build());
        });
    }

    public static void attach(ServerShip ship, Class<?> type, Object forces) {
        if (ship instanceof LoadedServerShip loaded) loaded.setAttachment(forces);
    }

    public interface Forces extends ShipPhysicsListener {
        void applyForces(PhysShip ship);
        default void applyForcesAndLookupPhysShips(PhysShip ship, Function1<? super Long, ? extends PhysShip> lookup) {}

        @Override
        default void physTick(PhysShip ship, PhysLevel level) {
            applyForces(ship);
            applyForcesAndLookupPhysShips(ship, level::getShipById);
        }
    }
}
