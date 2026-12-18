// Space War 0.6.18 uses VS's pre-2.4.11 Kotlin command argument classes.
// The old Java facade does not expose a Companion with the legacy descriptor.
function initializeCoreMod() {
  var Field = Java.type('org.objectweb.asm.tree.FieldInsnNode')
  var Call = Java.type('org.objectweb.asm.tree.MethodInsnNode')
  var prefix = 'org/valkyrienskies/mod/common/command/'
  var oldName = prefix + 'RelativeVector3'
  var newName = prefix + 'arguments/RelativeVector3'
  function migrate(value) {
    return String(value).split(oldName).join(newName)
  }
  return {
    'cfa_vssw_commands': {
      target: {type: 'CLASS', name: 'net.shao.valkyrien_space_war.commands.VsswCommands'},
      transformer: function (node) {
        for (var i = 0; i < node.methods.size(); i++) {
          var method = node.methods.get(i)
          for (var insn = method.instructions.getFirst(); insn != null; insn = insn.getNext()) {
            if ((insn instanceof Field || insn instanceof Call) && insn.owner.startsWith(oldName)) {
              insn.owner = migrate(insn.owner)
              insn.desc = migrate(insn.desc)
            }
          }
          if (method.localVariables != null) {
            for (var j = 0; j < method.localVariables.size(); j++) {
              var variable = method.localVariables.get(j)
              if (variable.desc.startsWith('L' + oldName)) variable.desc = migrate(variable.desc)
            }
          }
        }
        return node
      }
    }
  }
}
