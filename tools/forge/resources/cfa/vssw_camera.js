// Space War 0.6.18 still uses the VS 2.3 world and camera descriptors.
// Remap descriptors as well as lambda handles and locals before Mixin reads them.
function initializeCoreMod() {
  var Handle = Java.type('org.objectweb.asm.Handle')
  var Type = Java.type('org.objectweb.asm.Type')
  var Dynamic = Java.type('org.objectweb.asm.tree.InvokeDynamicInsnNode')
  var Cast = Java.type('org.objectweb.asm.tree.TypeInsnNode')
  var Frame = Java.type('org.objectweb.asm.tree.FrameNode')
  var Field = Java.type('org.objectweb.asm.tree.FieldInsnNode')
  var Call = Java.type('org.objectweb.asm.tree.MethodInsnNode')
  var Insn = Java.type('org.objectweb.asm.tree.InsnNode')
  var Opcodes = Java.type('org.objectweb.asm.Opcodes')
  var core = 'org/valkyrienskies/core/'
  var client = core + 'api/ships/ClientShip'
  var transform = core + 'impl/game/ships/ShipTransformImpl'
  var mapping = new (Java.type('java.util.HashMap'))()
  mapping.put(core + 'apigame/world/ShipWorldCore', core + 'internal/world/VsiShipWorld')
  mapping.put(core + 'apigame/world/ServerShipWorldCore', core + 'internal/world/VsiServerShipWorld')
  mapping.put(core + 'impl/game/ships/ShipObjectClient', client)
  var bridge = 'cfa/SpaceWar'
  var server = core + 'api/ships/ServerShip'
  var Var = Java.type('org.objectweb.asm.tree.VarInsnNode')
  mapping.put('org/valkyrienskies/mod/common/assembly/ShipAssemblyKt', bridge)
  mapping.put(core + 'impl/game/ships/ShipObjectServer', server)
  mapping.put(core + 'impl/game/ships/ShipDataCommon', server)
  mapping.put(core + 'impl/game/ships/PhysInertia', bridge + '$Motion')
  mapping.put('org/valkyrienskies/physics_api/PoseVel', bridge + '$Motion')
  ;['VSConstraint', 'VSForceConstraint', 'VSAttachmentConstraint'].forEach(function (name) {
    mapping.put(core + 'apigame/constraints/' + name, bridge + '$Link')
  })

  function delegate(method, args, result) {
    var code = method.instructions
    code.clear()
    method.tryCatchBlocks.clear()
    if (method.localVariables != null) method.localVariables.clear()
    for (var i = 0; i < args.length; i++) code.add(new Var(args[i], i))
    code.add(new Call(Opcodes.INVOKESTATIC, bridge, method.name, method.desc, false))
    code.add(new Insn(result))
  }
  function rename(value) {
    if (value == null) return null
    var names = mapping.keySet().iterator()
    var result = String(value)
    while (names.hasNext()) {
      var key = names.next()
      result = result.split(key).join(mapping.get(key))
    }
    return result
  }
  function frame(types) {
    if (types == null) return
    for (var k = 0; k < types.size(); k++) {
      var value = types.get(k)
      if (typeof value === 'string') types.set(k, rename(value))
    }
  }
  function migrate(output) {
    if (output.name.indexOf('/vs/inducer/') >= 0) {
      // VS 2.4 requires a concrete, final type for attachment registration.
      output.access |= Opcodes.ACC_FINAL
      output.interfaces.add(bridge + '$Forces')
    }
    var subclass = /\/(Slider|Hinge)ConstraintComponent$/.test(output.name)
    // The subclasses inherit the VS 2.4 implementation from ShipJoints.
    for (var f = output.fields.size() - 1; f >= 0; f--) {
      if (output.fields.get(f).desc.indexOf('/apigame/constraints/') >= 0) output.fields.remove(f)
    }
    for (var i = output.methods.size() - 1; i >= 0; i--) {
      var method = output.methods.get(i)
      var name = String(method.name)
      if ((subclass && (name === 'removeConstraints' || name === 'addConstraint')) ||
          name === 'createVSAttachmentConstraint' ||
          (/\/VsUtil$/.test(output.name) && /^(createNewConstraint|removeConstraint|updateConstraint)$/.test(name)) ||
          /^lambda\$(addConstraint|removeConstraints|loadBlueprint)\$/.test(name)) {
        output.methods.remove(i)
        continue
      }
      method.desc = rename(method.desc)
      if (name === 'loadBlueprint') {
        delegate(method, [Opcodes.ALOAD, Opcodes.ALOAD, Opcodes.ALOAD, Opcodes.ALOAD], Opcodes.RETURN)
        continue
      }
      if (name === 'getShipConstraintsID' || name === 'getConstraintsByID') {
        delegate(method, [Opcodes.ALOAD, name === 'getShipConstraintsID' ? Opcodes.LLOAD : Opcodes.ILOAD], Opcodes.ARETURN)
        continue
      }
      method.signature = rename(method.signature)
      if (method.localVariables != null) {
        for (var j = 0; j < method.localVariables.size(); j++) {
          var local = method.localVariables.get(j)
          local.desc = rename(local.desc)
          local.signature = rename(local.signature)
        }
      }
      var code = method.instructions
      for (var op = code.getFirst(); op != null; op = op.getNext()) {
        if (op instanceof Call || op instanceof Field) op.owner = rename(op.owner)
        if (op instanceof Call || op instanceof Field || op instanceof Cast || op instanceof Dynamic) {
          op.desc = rename(op.desc)
        }
        if (op instanceof Frame) {
          frame(op.local)
          frame(op.stack)
        }
        if (op instanceof Dynamic) {
          for (var k = 0; k < op.bsmArgs.length; k++) {
            var arg = op.bsmArgs[k]
            if (arg instanceof Handle) {
              op.bsmArgs[k] = new Handle(arg.getTag(), arg.getOwner(), arg.getName(), rename(arg.getDesc()), arg.isInterface())
            } else if (arg instanceof Type) {
              op.bsmArgs[k] = Type.getType(rename(arg.getDescriptor()))
            }
          }
        }
        if (op instanceof Call && op.owner === 'org/valkyrienskies/mod/common/VSGameUtilsKt' && op.name === 'getAllShips') {
          op.desc = '(Lnet/minecraft/world/level/Level;)L' + core + 'internal/ships/VsiQueryableShipData;'
        }
        if (op instanceof Call && op.owner.indexOf(core + 'internal/world/') === 0 &&
            (op.name === 'getAllShips' || op.name === 'getLoadedShips')) {
          op.desc = '()L' + core + 'internal/ships/VsiQueryableShipData;'
        }
        if (op instanceof Call && op.owner === server) {
          if (op.name === 'saveAttachment') {
            op.setOpcode(Opcodes.INVOKESTATIC)
            op.itf = false
            op.owner = bridge
            op.name = 'attach'
            op.desc = '(L' + server + ';Ljava/lang/Class;Ljava/lang/Object;)V'
          } else if (op.name === 'asShipDataCommon') {
            var previous = op.getPrevious()
            code.remove(op)
            op = previous
          } else if (op.name === 'setTransform') {
            op.setOpcode(Opcodes.INVOKEINTERFACE)
            op.itf = true
            op.name = 'unsafeSetTransform'
            op.desc = '(L' + core + 'api/bodies/properties/BodyTransform;)V'
          }
        }
        if (op instanceof Call && (op.owner === bridge + '$Link' || op.owner === bridge + '$Motion')) {
          op.setOpcode(Opcodes.INVOKEVIRTUAL)
          op.itf = false
        }
        if (op instanceof Call && op.desc === '()L' + bridge + '$Motion;') {
          op.setOpcode(Opcodes.INVOKESTATIC)
          op.itf = false
          op.owner = bridge
          op.name = 'motion'
          op.desc = '(L' + core + 'api/ships/PhysShip;)L' + bridge + '$Motion;'
        }
        if (op instanceof Call && op.owner === client && op.name === 'getRenderTransform') {
          op.setOpcode(Opcodes.INVOKEINTERFACE)
          op.itf = true
        }
        if (op.getOpcode() === Opcodes.NEW && op.desc === transform) {
          var ctor = op.getNext()
          while (ctor != null && !(ctor instanceof Call && ctor.owner === transform && ctor.name === '<init>')) {
            ctor = ctor.getNext()
          }
          if (ctor == null) throw new Error('Missing Space War camera transform constructor')
          var companion = transform + '$Companion'
          code.insertBefore(op, new Field(Opcodes.GETSTATIC, transform, 'Companion', 'L' + companion + ';'))
          if (ctor.desc === '(Lorg/joml/Vector3dc;Lorg/joml/Vector3dc;Lorg/joml/Quaterniondc;Lorg/joml/Vector3dc;)V') {
            code.remove(op.getNext()) // DUP
            var start = op.getPrevious()
            code.remove(op)
            op = start
            ctor.setOpcode(Opcodes.INVOKEVIRTUAL)
            ctor.owner = companion
            ctor.name = 'create'
            ctor.desc = ctor.desc.slice(0, -1) + 'L' + core + 'api/ships/properties/ShipTransform;'
            continue
          }
          code.insertBefore(op, new Call(Opcodes.INVOKEVIRTUAL, companion, 'createEmpty',
            '()L' + core + 'api/ships/properties/ShipTransform;', false))
          while (op !== ctor) {
            var next = op.getNext()
            code.remove(op)
            op = next
          }
          op = ctor.getPrevious()
          code.remove(ctor)
        }
      }
    }
    return output
  }
  var targets = {}
  ;['mixin.MixinCamera', 'event.ModClientEvent', 'function.vs.VsUtil', 'block.joint.model.ServoCylinder_Model',
    'function.vs.inducer.BlockEntityShipForcesInducer', 'function.vs.inducer.GlobalShipForcesInducer',
    'function.vs.inducer.LookupShipsForceInducer',
    'block.assembler.ShipAssembler', 'function.schematic.VsswVsManager', 'block.joint.base.CommandConstraintComponent',
    'block.joint.base.HingeConstraintComponent', 'block.joint.base.SliderConstraintComponent'].forEach(function (name) {
    targets['cfa_vssw_' + name] = {
      target: {type: 'CLASS', name: 'net.shao.valkyrien_space_war.' + name},
      transformer: migrate
    }
  })
  return targets
}
