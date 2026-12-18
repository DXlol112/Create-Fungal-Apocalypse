package cfa.mixin;

import cfa.SpaceWar;
import java.util.ArrayList;
import java.util.Arrays;
import net.minecraft.server.level.ServerLevel;
import net.shao.valkyrien_space_war.block.joint.base.AbstractServoMotorBE;
import net.shao.valkyrien_space_war.block.joint.base.CommandConstraintComponent;
import net.shao.valkyrien_space_war.block.joint.base.HingeConstraintComponent;
import net.shao.valkyrien_space_war.block.joint.base.SliderConstraintComponent;
import net.shao.valkyrien_space_war.function.vs.VsConstraintUtil.AttachmentConstraintRecord;
import org.joml.Quaterniond;
import org.valkyrienskies.core.internal.joints.VSD6Joint;
import org.valkyrienskies.core.internal.joints.VSJoint;
import org.valkyrienskies.core.internal.joints.VSJointPose;
import org.valkyrienskies.core.internal.joints.VSPrismaticJoint;
import org.valkyrienskies.core.internal.joints.VSRevoluteJoint;
import org.valkyrienskies.core.internal.joints.VSSphericalJoint;
import org.spongepowered.asm.mixin.Final;
import org.spongepowered.asm.mixin.Mixin;
import org.spongepowered.asm.mixin.Overwrite;
import org.spongepowered.asm.mixin.Shadow;
import org.spongepowered.asm.mixin.Unique;

@Mixin(value = CommandConstraintComponent.class, remap = false)
abstract class ShipJoints {
    @Unique private AttachmentConstraintRecord[] cfa$anchors;
    @Shadow @Final protected AbstractServoMotorBE be;
    @Shadow protected float[] currentValue;
    @Shadow protected ArrayList<Integer> constraintIds;
    @Shadow protected AttachmentConstraintRecord attachment;
    @Shadow protected abstract Quaterniond getRotationYFromState();

    @Overwrite
    public void removeConstraintAndCollision(boolean reset) {
        if (attachment == null || !(be.m_58904_() instanceof ServerLevel level) || level.m_7654_().m_129918_()) return;
        removeConstraints(level);
        attachment = null;
        if (reset) currentValue = new float[4];
    }

    @Overwrite
    public void removeConstraints(ServerLevel level) {
        var api = SpaceWar.physics(level);
        constraintIds.forEach(api::removeJoint);
        constraintIds = new ArrayList<>();
        cfa$anchors = null;
        if (attachment != null && attachment.shipId0() >= 0 && attachment.shipId1() >= 0)
            api.enableCollisionBetween(attachment.shipId0(), attachment.shipId1());
    }

    @Overwrite
    protected void addConstraint(ServerLevel level, AttachmentConstraintRecord main) {
        cfa$connect(level, main, main);
    }

    @Overwrite
    protected void addConstraint(ServerLevel level, AttachmentConstraintRecord main,
            AttachmentConstraintRecord a, AttachmentConstraintRecord b, AttachmentConstraintRecord c) {
        cfa$connect(level, main, a, b, c);
    }

    @Unique
    private void cfa$connect(ServerLevel level, AttachmentConstraintRecord main, AttachmentConstraintRecord... anchors) {
        // Space War requests an update every tick, including stationary motors.
        if (main.equals(attachment) && Arrays.equals(cfa$anchors, anchors)) return;
        removeConstraints(level);
        cfa$anchors = anchors;
        var api = SpaceWar.physics(level);
        var ids = constraintIds;
        attachment = main;
        Long first = main.shipId0() < 0 ? null : main.shipId0();
        Long second = main.shipId1() < 0 ? null : main.shipId1();
        if (first != null && second != null) api.disableCollisionBetween(first, second);
        // Space War drives along local Y, VS joints along local X. Position
        // control uses three spherical anchors. PD uses one free axis.
        var axis = new Quaterniond(getRotationYFromState()).rotateZ(Math.PI / 2).normalize();
        for (var anchor : anchors) {
            var a = new VSJointPose(anchor.localPos0(), axis);
            var b = new VSJointPose(anchor.localPos1(), axis);
            VSJoint joint;
            if (anchors.length == 1 && (Object)this instanceof HingeConstraintComponent) {
                joint = new VSRevoluteJoint(first, a, second, b, null, 1e-10, null, null, null, null, true);
            } else if (anchors.length == 1 && (Object)this instanceof SliderConstraintComponent) {
                var limit = new VSD6Joint.LinearLimitPair(-15f, 15f, null, null, null, null);
                joint = new VSPrismaticJoint(first, a, second, b, null, 1e-10, limit);
            } else {
                joint = new VSSphericalJoint(first, a, second, b, null, 1e-10, null);
            }
            api.addJoint(joint, 0, id -> level.m_7654_().execute(() -> {
                // A motor can disconnect or change commands before the physics reply.
                if (constraintIds == ids) ids.add(id);
                else api.removeJoint(id);
            }));
        }
        be.m_6596_();
    }
}
