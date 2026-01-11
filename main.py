import os
import discord
import asyncio
from dotenv import load_dotenv
from discord.ext import commands
import yt_dlp
from dotenv import load_dotenv
from utils.economy import add_coins, remove_coins, get_coins, add_card, get_cards
from utils.gacha import get_random_character, create_collage

# ---------------- CONFIG ---------------- #

load_dotenv()
TOKEN = os.getenv("DISCORD_TOKEN")
ADMIN_ID = 1415170578817613972

intents = discord.Intents.default()
intents.message_content = True
intents.voice_states = True

bot = commands.Bot(command_prefix="!!", intents=intents)

COST_PER_PULL = 10
RARITY_ORDER = {"UR": 5, "SSR": 4, "SR": 3, "R": 2, "C": 1}

# ---------------- MUSIC QUEUE ---------------- #

music_queues = {}

def get_queue(guild_id):
    if guild_id not in music_queues:
        music_queues[guild_id] = []
    return music_queues[guild_id]

# ---------------- INVENTARIO ---------------- #

class InventoryView(discord.ui.View):
    def __init__(self, cards, author_id, page=0):
        super().__init__(timeout=60)
        cards.sort(key=lambda c: RARITY_ORDER.get(c["rarity"], 0), reverse=True)
        self.cards = cards
        self.page = page
        self.author_id = author_id
        self.per_page = 10

    def get_embed(self):
        total = len(self.cards)
        start = self.page * self.per_page
        end = start + self.per_page

        embed = discord.Embed(
            title=f"Inventario ({total} cartas)",
            description="\n".join(
                f"**{i+1+start}.** {c['name']} [{c['rarity']}] ×{c['count']}"
                for i, c in enumerate(self.cards[start:end])
            ),
            color=0x00ff99
        )
        embed.set_footer(text=f"Página {self.page+1}/{(total-1)//self.per_page + 1}")
        return embed

    async def update(self, interaction):
        await interaction.response.edit_message(embed=self.get_embed(), view=self)

    @discord.ui.button(label="◀️", style=discord.ButtonStyle.secondary)
    async def previous(self, interaction, _):
        if interaction.user.id != self.author_id:
            return
        if self.page > 0:
            self.page -= 1
            await self.update(interaction)

    @discord.ui.button(label="▶️", style=discord.ButtonStyle.secondary)
    async def next(self, interaction, _):
        if interaction.user.id != self.author_id:
            return
        if (self.page + 1) * self.per_page < len(self.cards):
            self.page += 1
            await self.update(interaction)

# ---------------- MUSIC CONTROLS ---------------- #

class MusicControls(discord.ui.View):
    def __init__(self, vc, guild_id):
        super().__init__(timeout=None)
        self.vc = vc
        self.guild_id = guild_id

    @discord.ui.button(emoji="⏸️", style=discord.ButtonStyle.secondary)
    async def pause(self, interaction, _):
        if self.vc.is_playing():
            self.vc.pause()
            await interaction.response.send_message("⏸️ Pausado", ephemeral=True)

    @discord.ui.button(emoji="▶️", style=discord.ButtonStyle.secondary)
    async def resume(self, interaction, _):
        if self.vc.is_paused():
            self.vc.resume()
            await interaction.response.send_message("▶️ Reanudado", ephemeral=True)

    @discord.ui.button(emoji="⏭️", style=discord.ButtonStyle.secondary)
    async def skip(self, interaction, _):
        if self.vc.is_playing():
            self.vc.stop()
            await interaction.response.send_message("⏭️ Skip", ephemeral=True)

    @discord.ui.button(emoji="⏹️", style=discord.ButtonStyle.danger)
    async def stop(self, interaction, _):
        queue = get_queue(self.guild_id)
        queue.clear()
        await self.vc.disconnect()
        await interaction.response.send_message("⏹️ Música detenida")

    @discord.ui.button(emoji="📜", style=discord.ButtonStyle.primary)
    async def queue(self, interaction, _):
        queue = get_queue(self.guild_id)
        if not queue:
            await interaction.response.send_message("📭 Cola vacía", ephemeral=True)
            return

        desc = "\n".join(f"{i+1}. {q['title']}" for i, q in enumerate(queue))
        embed = discord.Embed(title="📜 Queue", description=desc, color=0x00ffaa)
        await interaction.response.send_message(embed=embed, ephemeral=True)

# ---------------- MUSIC FUNCTIONS ---------------- #

async def play_next(guild, channel):
    queue = get_queue(guild.id)
    if not queue:
        return

    data = queue.pop(0)
    vc = guild.voice_client

    def after(_):
        fut = asyncio.run_coroutine_threadsafe(
            play_next(guild, channel), bot.loop
        )
        try:
            fut.result()
        except:
            pass

    vc.play(
        discord.FFmpegPCMAudio(data["url"], options="-vn"),
        after=after
    )

    embed = discord.Embed(title="🎶 Now Playing", color=discord.Color.orange())
    embed.add_field(
        name="Track:",
        value=f"[{data['title']}]({data['webpage_url']})",
        inline=False
    )
    embed.add_field(
        name="Requested by:",
        value=data["requester"].mention,
        inline=True
    )

    if data.get("thumbnail"):
        embed.set_thumbnail(url=data["thumbnail"])

    await channel.send(embed=embed, view=MusicControls(vc, guild.id))

# ---------------- EVENTS ---------------- #

@bot.event
async def on_ready():
    print(f"Bot conectado como {bot.user}")

@bot.event
async def on_message(message):
    if message.author.bot:
        return

    content = message.content.strip()
    lower = content.lower()

    add_coins(message.author.id, 2)

    # ---- !coins ----
    if lower == "!!coins":
        await message.channel.send(
            f"{message.author.mention} tienes **{get_coins(message.author.id)}** monedas 💰"
        )
        return

    # ---- !addcoins ----
    if lower.startswith("!!addcoins"):
        if message.author.id != ADMIN_ID or not message.mentions:
            return
        add_coins(message.mentions[0].id, 100)
        await message.channel.send("✅ Monedas añadidas")
        return

    # ---- !tirar ----
    if lower == "!!tirar":
        if get_coins(message.author.id) < COST_PER_PULL:
            await message.channel.send("No tienes suficientes monedas.")
            return

        remove_coins(message.author.id, COST_PER_PULL)
        name, rarity, path = get_random_character()
        add_card(message.author.id, name, rarity)

        embed = discord.Embed(
            title=f"🎉 ¡Has obtenido {name}!",
            description=f"Rareza: **{rarity}**"
        )
        embed.set_image(url="attachment://card.png")

        await message.channel.send(
            embed=embed,
            file=discord.File(path, filename="card.png")
        )
        return

    # ---- !multi ----
    if lower.startswith("!!multi"):
        parts = content.split()
        if len(parts) < 2:
            return

        n = int(parts[1])
        total_cost = n * COST_PER_PULL

        if get_coins(message.author.id) < total_cost:
            await message.channel.send("No tienes suficientes monedas.")
            return

        remove_coins(message.author.id, total_cost)

        results = []
        images = []

        for _ in range(n):
            name, rarity, path = get_random_character()
            add_card(message.author.id, name, rarity)
            results.append(f"**{name}** [{rarity}]")
            images.append(path)

        collage = create_collage(images)

        embed = discord.Embed(
            title=f"🎉 {message.author.name} tiró {n} veces",
            description="\n".join(results)
        )
        embed.set_image(url="attachment://collage.png")

        await message.channel.send(
            embed=embed,
            file=discord.File(collage, filename="collage.png")
        )
        return

    # ---- !inv ----
    if lower in ("!!inv", "!!inventario"):
        cards = get_cards(message.author.id)
        if not cards:
            await message.channel.send("No tienes cartas.")
            return

        view = InventoryView(cards, message.author.id)
        await message.channel.send(embed=view.get_embed(), view=view)
        return

    # ---- !vender ----
    if lower == "!!vender":
        from utils.economy import load_data, save_data
        cards = get_cards(message.author.id)
        prices = {"C": 2, "R": 5, "SR": 12, "SSR": 25, "UR": 60}

        total = sum(
            (c["count"] - 1) * prices.get(c["rarity"], 1)
            for c in cards if c["count"] > 1
        )

        if total == 0:
            await message.channel.send("No tienes repetidas.")
            return

        data = load_data()
        uid = str(message.author.id)

        for k in data[uid]["cards"]:
            data[uid]["cards"][k]["count"] = 1

        data[uid]["coins"] += total
        save_data(data)

        await message.channel.send(f"💰 Ganaste **{total}** monedas.")
        return

    # ---- !play ----
    if lower.startswith("!!play"):
        if not message.author.voice:
            return

        url = content.split(maxsplit=1)[1]
        vc = message.guild.voice_client
        if not vc:
            vc = await message.author.voice.channel.connect()

        with yt_dlp.YoutubeDL({"format": "bestaudio", "quiet": True}) as ydl:
            info = ydl.extract_info(url, download=False)

        queue = get_queue(message.guild.id)
        queue.append({
            "url": info["url"],
            "title": info["title"],
            "webpage_url": info["webpage_url"],
            "thumbnail": info.get("thumbnail"),
            "requester": message.author
        })

        if not vc.is_playing():
            await play_next(message.guild, message.channel)

        return

    # ---- !stop ----
    if lower == "!!stop":
        if message.guild.voice_client:
            await message.guild.voice_client.disconnect()
        return

    await bot.process_commands(message)

bot.run(TOKEN)
