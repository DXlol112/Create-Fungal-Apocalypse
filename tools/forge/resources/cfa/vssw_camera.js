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
    for (var i = 0; i < output.methods.size(); i++) {
      var method = output.methods.get(i)
      method.desc = rename(method.desc)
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
        if (op instanceof Call && op.owner === core + 'api/ships/ServerShip' && op.name === 'saveAttachment' &&
            op.desc === '(Ljava/lang/Class;Ljava/lang/Object;)V') {
          op.desc = '(Ljava/lang/Class;Ljava/lang/Object;)Ljava/lang/Void;'
          code.insert(op, new Insn(Opcodes.POP))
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
    'function.schematic.VsswVsManager', 'block.joint.base.CommandConstraintComponent',
    'block.joint.base.HingeConstraintComponent', 'block.joint.base.SliderConstraintComponent'].forEach(function (name) {
    targets['cfa_vssw_' + name] = {
      target: {type: 'CLASS', name: 'net.shao.valkyrien_space_war.' + name},
      transformer: migrate
    }
  })
  return targets
}
