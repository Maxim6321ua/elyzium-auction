"""What may be sold and which category an item goes to."""

FORBIDDEN = {
    "minecraft:barrier", "minecraft:bedrock", "minecraft:command_block", "minecraft:chain_command_block",
    "minecraft:repeating_command_block", "minecraft:command_block_minecart", "minecraft:structure_block",
    "minecraft:structure_void", "minecraft:jigsaw", "minecraft:allow", "minecraft:deny", "minecraft:border_block",
    "minecraft:light_block", "minecraft:debug_stick", "minecraft:spawner", "minecraft:mob_spawner",
    "minecraft:trial_spawner", "minecraft:vault", "minecraft:end_portal_frame", "minecraft:reinforced_deepslate",
    "minecraft:knowledge_book", "minecraft:portal", "minecraft:end_portal", "minecraft:end_gateway",
}
MINE_PICKAXE_MARK = "§0mines"

CATEGORIES = [
    ("ores", "Руда й самоцвіти", "textures/items/diamond"),
    ("blocks", "Блоки", "textures/blocks/brick"),
    ("combat", "Зброя й броня", "textures/items/diamond_sword"),
    ("tools", "Інструменти", "textures/items/diamond_pickaxe"),
    ("books", "Зачаровані книги", "textures/items/book_enchanted"),
    ("food", "Їжа", "textures/items/apple_golden"),
    ("other", "Інше", "textures/items/chest_minecart"),
]
CATEGORY_NAMES = {key: name for key, name, _icon in CATEGORIES}

_ORES = (
    "raw_iron", "raw_gold", "raw_copper", "iron_ingot", "gold_ingot", "copper_ingot", "netherite_ingot",
    "netherite_scrap", "diamond", "emerald", "coal", "charcoal", "redstone", "lapis_lazuli", "quartz",
    "amethyst_shard", "iron_nugget", "gold_nugget", "_ore", "ancient_debris", "echo_shard", "prismarine_shard",
    "prismarine_crystals", "glowstone_dust",
)
_COMBAT = ("sword", "bow", "crossbow", "trident", "mace", "helmet", "chestplate", "leggings", "boots",
           "shield", "elytra", "arrow", "turtle_helmet", "horse_armor", "wolf_armor", "totem")
_TOOLS = ("pickaxe", "shovel", "_hoe", "_axe", "shears", "fishing_rod", "flint_and_steel", "brush",
          "spyglass", "compass", "clock", "lead", "name_tag", "saddle", "bucket", "carrot_on_a_stick")
_FOOD = ("apple", "bread", "beef", "porkchop", "mutton", "chicken", "rabbit", "cod", "salmon", "potato",
         "carrot", "beetroot", "melon_slice", "cookie", "pie", "cake", "stew", "soup", "berries", "honey_bottle",
         "dried_kelp", "chorus_fruit", "tropical_fish", "pufferfish")
_BLOCKS = ("planks", "_log", "_wood", "stone", "brick", "cobble", "deepslate", "andesite", "diorite", "granite",
           "tuff", "calcite", "sand", "gravel", "dirt", "grass_block", "glass", "wool", "concrete", "terracotta",
           "_slab", "_stairs", "_wall", "fence", "_block", "obsidian", "quartz_", "prismarine", "purpur", "blackstone",
           "basalt", "netherrack", "end_stone", "copper", "mud", "moss", "leaves", "clay", "ice", "snow", "sponge",
           "lantern", "torch", "door", "trapdoor", "glowstone", "sea_lantern", "froglight", "shroomlight",
           "bookshelf", "chest", "barrel", "furnace", "crafting_table", "anvil", "carpet", "bed")


def short(item_id: str) -> str:
    return item_id.split(":", 1)[-1]


def forbidden_reason(item_id: str, lore: list[str]) -> str | None:
    if not item_id.startswith("minecraft:"):
        return "server_item"
    if item_id in FORBIDDEN:
        return "item"
    name = short(item_id)
    if name.endswith("spawn_egg"):
        return "spawn_egg"
    if any(MINE_PICKAXE_MARK in line for line in lore):
        return "mine_pickaxe"
    return None


def category(item_id: str, enchanted: bool) -> str:
    name = short(item_id)
    if name == "enchanted_book":
        return "books"
    # tools first: "netherite_pickaxe" must not land in ores because of "netherite"
    if any(part in name for part in _TOOLS) and not name.endswith("_ore"):
        return "tools"
    if any(part in name for part in _COMBAT):
        return "combat"
    if any(part in name for part in _ORES) and not name.endswith(("_block", "_stairs", "_slab")):
        return "ores"
    if any(part in name for part in _FOOD):
        return "food"
    if any(part in name for part in _BLOCKS):
        return "blocks"
    return "other"
