// Capture the registries of this world after data packs and recipes have loaded.
function cfaExportRegistry(server) {
  const registries = Java.loadClass('net.minecraftforge.registries.ForgeRegistries')
  const ids = registry => {
    const result = []
    registry.getKeys().forEach(key => result.push(String(key)))
    return result.sort()
  }
  const recipes = []
  server.recipeManager.getRecipes().forEach(recipe => {
    const stack = recipe.getResultItem(server.registryAccess())
    recipes.push([String(recipe.getId()), String(registries.ITEMS.getKey(stack.item))])
  })
  JsonIO.write('local/cfa-quest-registry.json', {
    items: ids(registries.ITEMS),
    entities: ids(registries.ENTITY_TYPES),
    recipes: recipes
  })
  console.info('CFA Quest Registry: ' + recipes.length + ' recipes')
}

ServerEvents.loaded(event => cfaExportRegistry(event.server))
ServerEvents.commandRegistry(event => {
  event.register(event.commands.literal('cfa_registry').requires(source => source.hasPermission(2))
    .executes(context => {
      cfaExportRegistry(context.source.server)
      return 1
    }))
})
