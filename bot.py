import os
import discord
from discord.ext import commands
from discord.ui import View, Button, Select, Modal, TextInput

# ================= CONFIG =================
TOKEN = os.getenv("TOKEN")  # <-- REQUIRED FOR RENDER

GUILD_ID = 1147723588485533846
CATEGORY_ID = 1423085959897153660
MIDDLEMAN_ROLE_ID = 1407792036156805291

COLOR_BLUE = 0x3498db

PANEL_IMAGE = "https://cdn.discordapp.com/attachments/1448695049729609839/1450915454049714267/IMG_3501.jpg"
TICKET_IMAGE = "https://cdn.discordapp.com/attachments/1445419555265450084/1451324837359390911/image.png"

CUSTOM_MESSAGE = (
    "1. Seller gives the items to the middleman\n"
    "2. Buyer gives the payment to the seller\n"
    "3. Middleman gives the items to the buyer"
)

# ================= BOT =================
intents = discord.Intents.default()
intents.members = True

bot = commands.Bot(command_prefix="!", intents=intents)

claimed_tickets: dict[int, int] = {}

# ================= HELPERS =================
def is_admin(member: discord.Member) -> bool:
    return member.guild_permissions.administrator

def is_middleman(member: discord.Member) -> bool:
    return any(r.id == MIDDLEMAN_ROLE_ID for r in member.roles)

# ================= MODAL =================
class TicketModal(Modal, title="Middleman Request"):
    trading_with = TextInput(
        label="Who are you trading with?",
        placeholder="Use {user}, @mention, username, or ID"
    )
    details = TextInput(
        label="Trading Details",
        style=discord.TextStyle.long,
        placeholder="Explain the trade, payment, items, etc."
    )

    def __init__(self, game: str):
        super().__init__()
        self.game = game

    async def on_submit(self, interaction: discord.Interaction):
        guild = interaction.guild
        category = guild.get_channel(CATEGORY_ID) or await guild.fetch_channel(CATEGORY_ID)
        mm_role = guild.get_role(MIDDLEMAN_ROLE_ID)

        if not mm_role:
            return await interaction.response.send_message(
                "❌ Middleman role not found.", ephemeral=True
            )

        overwrites = {
            guild.default_role: discord.PermissionOverwrite(view_channel=False),
            interaction.user: discord.PermissionOverwrite(view_channel=True),
            mm_role: discord.PermissionOverwrite(view_channel=True),
        }

        channel = await guild.create_text_channel(
            name=f"mm-{interaction.user.name}",
            category=category,
            overwrites=overwrites
        )

        embed = discord.Embed(
            title="SAB | Middleman Ticket",
            color=COLOR_BLUE,
            description=(
                f"**Game:** {self.game}\n"
                f"**Opened by:** {interaction.user.mention}\n"
                f"**Trading With:** {self.trading_with.value}\n\n"
                f"**Trading Details:**\n{self.details.value}"
            )
        )
        embed.set_image(url=TICKET_IMAGE)

        await channel.send(
            content=f"<@&{MIDDLEMAN_ROLE_ID}>",
            embed=embed,
            view=TicketView()
        )

        await interaction.response.send_message(
            f"✅ Ticket created: {channel.mention}",
            ephemeral=True
        )

# ================= VIEWS =================
class GameSelect(Select):
    def __init__(self):
        super().__init__(
            placeholder="Select a game",
            options=[
                discord.SelectOption(label="Steal a Brainrot"),
                discord.SelectOption(label="Plants vs Brainrot"),
                discord.SelectOption(label="Minecraft"),
            ]
        )

    async def callback(self, interaction: discord.Interaction):
        await interaction.response.send_modal(
            TicketModal(self.values[0])
        )

class PanelView(View):
    def __init__(self):
        super().__init__(timeout=300)
        self.add_item(GameSelect())

class TicketView(View):
    def __init__(self):
        super().__init__(timeout=None)

    @discord.ui.button(
        label="Claim",
        style=discord.ButtonStyle.green,
        custom_id="ticket_claim"
    )
    async def claim_btn(self, interaction: discord.Interaction, button: Button):
        if not is_middleman(interaction.user):
            return await interaction.response.send_message(
                "❌ No permission.", ephemeral=True
            )

        if interaction.channel.id in claimed_tickets:
            return await interaction.response.send_message(
                "❌ Ticket already claimed.", ephemeral=True
            )

        claimed_tickets[interaction.channel.id] = interaction.user.id
        button.disabled = True
        button.label = "Claimed"

        await interaction.message.edit(view=self)
        await interaction.response.send_message(
            f"🛡️ Claimed by {interaction.user.mention}"
        )

    @discord.ui.button(
        label="Close",
        style=discord.ButtonStyle.red,
        custom_id="ticket_close"
    )
    async def close_btn(self, interaction: discord.Interaction, button: Button):
        await interaction.channel.delete()

# ================= SLASH COMMANDS =================
@bot.tree.command(
    name="middleman",
    description="Send middleman panel",
    guild=discord.Object(id=GUILD_ID)
)
async def middleman(interaction: discord.Interaction):
    if not is_admin(interaction.user):
        return await interaction.response.send_message(
            "❌ Admin only.", ephemeral=True
        )

    embed = discord.Embed(
        title="SAB Middleman",
        description="Select a game below to request a middleman.",
        color=COLOR_BLUE
    )
    embed.set_image(url=PANEL_IMAGE)

    await interaction.response.send_message(
        embed=embed,
        view=PanelView()
    )

@bot.tree.command(
    name="info",
    description="Show middleman info",
    guild=discord.Object(id=GUILD_ID)
)
async def info(interaction: discord.Interaction):
    embed = discord.Embed(
        title="📌 Middleman Info",
        description=CUSTOM_MESSAGE,
        color=COLOR_BLUE
    )
    await interaction.response.send_message(embed=embed)

# ================= READY =================
@bot.event
async def on_ready():
    bot.add_view(TicketView())  # persistent buttons
    await bot.tree.sync(guild=discord.Object(id=GUILD_ID))

    print(f"✅ Logged in as {bot.user}")
    print("✅ Bot fully running")

# ================= RUN =================
if not TOKEN:
    raise RuntimeError("TOKEN environment variable not set")

bot.run(TOKEN)
