ServerEvents.recipes(event => {
  const stoneToolIngredients = { C: 'minecraft:cobblestone', S: 'minecraft:stick' };
  const stoneTools = [
    ['stone_axe', ['CC', 'SC', 'S '], 'axe_fix_1'],
    ['stone_axe', ['CC', 'CS', ' S'], 'axe_fix_2'],
    ['stone_pickaxe', ['CCC', ' S ', ' S '], 'pickaxe_fix'],
    ['stone_shovel', ['C', 'S', 'S'], 'shovel_fix'],
  ];
  ['stone_axe', 'stone_pickaxe', 'stone_shovel'].forEach(tool => event.remove({ id: 'minecraft:' + tool }));
  stoneTools.forEach(([tool, pattern, id]) => {
    event.shaped('minecraft:' + tool, pattern, stoneToolIngredients).id('spore_infection_modpack:' + id);
  });

  if (Platform.isLoaded('create_quarry')) {
    event.replaceInput({ id: 'create_quarry:quarry' }, 'create:brass_casing', 'create:precision_mechanism');
  }
  if (Platform.isLoaded('createsifter')) {
    event.custom({
      type: 'createsifter:sifting',
      ingredients: [{ item: 'createsifter:advanced_brass_mesh' }, { item: 'minecraft:gravel' }],
      processingTime: 500,
      results: [
        { item: 'create:crushed_raw_copper', chance: 0.10 },
        { item: 'create:crushed_raw_zinc', chance: 0.10 },
        { item: 'create:crushed_raw_gold', chance: 0.05 },
        { item: 'create:crushed_raw_iron', chance: 0.15 },
        { item: 'minecraft:lapis_lazuli', chance: 0.10 },
        { item: 'minecraft:diamond', chance: 0.006 },
        { item: 'minecraft:emerald', chance: 0.003 },
        { item: 'create:experience_nugget', chance: 0.10 },
      ],
    }).id('createsifter:sifting/gravel_advanced_brass_mesh');
    event.custom({
      type: 'createsifter:sifting',
      ingredients: [{ item: 'minecraft:soul_sand' }, { item: 'createsifter:advanced_brass_mesh' }],
      processingTime: 500,
      results: [
        { item: 'minecraft:quartz', chance: 0.45 },
        { item: 'minecraft:quartz', chance: 0.15 },
        { item: 'minecraft:ghast_tear', chance: 0.008 },
        { item: 'create:experience_nugget', chance: 0.20 },
      ],
    }).id('createsifter:sifting/soul_sand_advanced_brass_mesh');
  }

  if (Platform.isLoaded('mekanism')) {
    event.custom({
      type: 'mekanism:mek_data',
      pattern: ['ACA', 'SRS', 'TXT'],
      key: {
        A: { tag: 'mekanism:alloys/atomic' },
        C: { tag: 'forge:circuits/ultimate' },
        R: { item: 'mekanism:robit' },
        S: { item: 'mekanism:logistical_sorter' },
        T: { item: 'mekanism:teleportation_core' },
        X: { item: 'immersiveengineering:component_electronic_adv' },
      },
      result: { item: 'mekanism:digital_miner' },
    }).id('mekanism:digital_miner');
  }

  if (Platform.isLoaded('lrtactical')) {
    var tacticalRecipes = [
      {
        path: 'throwable/molotov',
        kind: 'throwable',
        key: 'ThrowableId',
        id: 'lrtactical:molotov',
        materials: [{ item: 'create:precision_mechanism', count: 1 }, { item: 'create:iron_sheet', count: 2 }],
      },
      {
        path: 'consumable/ai2',
        kind: 'consumable',
        key: 'ConsumableId',
        id: 'lrtactical:ai2',
        materials: [{ item: 'minecraft:leather', count: 1 }, { item: 'minecraft:paper', count: 2 },
          { item: 'minecraft:glistering_melon_slice', count: 1 }, { item: 'minecraft:golden_carrot', count: 1 },
          { item: 'create:iron_sheet', count: 1 }],
      },
      {
        path: 'consumable/carfak',
        kind: 'consumable',
        key: 'ConsumableId',
        id: 'lrtactical:carfak',
        materials: [{ item: 'minecraft:leather', count: 2 }, { item: 'minecraft:paper', count: 2 },
          { item: 'minecraft:redstone', count: 1 }, { item: 'minecraft:ink_sac', count: 1 },
          { item: 'immersiveengineering:component_iron', count: 1 }],
      },
    ];
    tacticalRecipes.forEach(recipe => {
      var itemType = `lrtactical:${recipe.kind}`;
      var nbt = {};
      nbt[recipe.key] = recipe.id;
      event.custom({
        type: 'tacz:gun_smith_table_crafting',
        materials: recipe.materials.map(material => ({ item: { item: material.item }, count: material.count })),
        result: { type: 'custom', group: itemType, item: { item: itemType, nbt: nbt, count: 1 } },
      }).id(`lrtactical:${recipe.path}`);
    });
  }

  if (Platform.isLoaded('fracturepoint')) {
    event.custom({
      type: 'fracturepoint:industrial_press',
      ingredients: [{ item: 'fracturepoint:steel_blend' }, { item: 'immersiveengineering:plate_steel' }],
      result: { item: 'fracturepoint:steel_plate' },
      processTime: 260,
    }).id('fracturepoint:industrial_press/steel_plate');
  }

  if (Platform.isLoaded('vs_eureka')) {
    event.replaceInput({ id: 'vs_eureka:engine' }, 'minecraft:iron_ingot', 'create:precision_mechanism');
  }

  if (Platform.isLoaded('vfl')) {
    event.replaceInput({ id: 'vfl:battery_ultra_from_scratch' }, '#forge:raw_materials/copper', 'create:copper_sheet');
    event.replaceInput({ id: /^vfl:battery_ultra(?:_from_scratch)?$/ }, '#forge:storage_blocks/redstone',
      'immersiveengineering:component_iron');
  }

  if (Platform.isLoaded('patchouli')) {
    event.shapeless(Item.of('patchouli:guide_book', '{"patchouli:book":"cfa:field_manual"}'),
      ['minecraft:book', 'minecraft:compass']).id('cfa:field_manual');
  }
});
