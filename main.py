import discord
from discord.ext import commands
from config import token
from logic import Pokemon

intents = discord.Intents.default()
intents.message_content = True

# İsim olarak @everyone yazılırsa kimse etiketlenmesin
bot = commands.Bot(command_prefix='!', intents=intents, help_command=None,
                   allowed_mentions=discord.AllowedMentions.none())


@bot.event
async def on_ready():
    print(f'Giriş yapıldı: {bot.user.name}')


@bot.event
async def on_command_error(ctx, error):
    if isinstance(error, commands.CommandOnCooldown):
        await ctx.send(f"Pokémonun dinleniyor. {error.retry_after:.0f} saniye sonra tekrar dene.")
    elif isinstance(error, commands.MissingRequiredArgument):
        await ctx.send("Eksik bilgi. Örnek: !isim Pika veya !hava Ankara")
    elif not isinstance(error, commands.CommandNotFound):
        print(f"Hata: {error!r}")
        await ctx.send("Bir şeyler ters gitti, tekrar deneyin.")


async def send_pokemon(ctx, pokemon):
    await ctx.send(await pokemon.info())
    image_url = await pokemon.get_img()
    if image_url:
        embed = discord.Embed()
        embed.set_image(url=image_url)
        await ctx.send(embed=embed)
    else:
        await ctx.send("Pokémonun görüntüsü yüklenemedi!")


async def find_pokemon(ctx):
    pokemon = Pokemon.pokemons.get(ctx.author.name)
    if not pokemon:
        await ctx.send("Önce !go yazarak bir Pokémon oluşturun.")
    return pokemon


@bot.command()
async def go(ctx):
    """Pokémonunu oluşturur"""
    if ctx.author.name in Pokemon.pokemons:
        await ctx.send("Zaten kendi Pokémonunuzu oluşturdunuz!")
        return
    await send_pokemon(ctx, Pokemon(ctx.author.name))


@bot.command()
async def durum(ctx):
    """Pokémonunun bilgilerini gösterir"""
    pokemon = await find_pokemon(ctx)
    if pokemon:
        await send_pokemon(ctx, pokemon)


@bot.command()
@commands.cooldown(1, 30, commands.BucketType.user)
async def yemek(ctx):
    """Pokémonunu besler"""
    pokemon = await find_pokemon(ctx)
    if pokemon:
        await ctx.send(await pokemon.feed())


@bot.command()
@commands.cooldown(1, 60, commands.BucketType.user)
async def spor(ctx):
    """Antrenman yaptırır"""
    pokemon = await find_pokemon(ctx)
    if pokemon:
        await ctx.send(await pokemon.train())


@bot.command()
@commands.cooldown(1, 300, commands.BucketType.user)
async def hava(ctx, *, city):
    """Şehrin havasına göre bonus XP verir"""
    pokemon = await find_pokemon(ctx)
    if pokemon:
        result = await pokemon.weather_bonus(city)
        await ctx.send(result or "Hava durumu alınamadı. Şehir adını kontrol edin.")


@bot.command()
async def seviye(ctx):
    """Seviye ve XP durumunu gösterir"""
    pokemon = await find_pokemon(ctx)
    if pokemon:
        await ctx.send(f"Seviye: {pokemon.level} | XP: {pokemon.xp}/{pokemon.level * 20}")


@bot.command()
async def basarilar(ctx):
    """Kazandığın başarıları listeler"""
    pokemon = await find_pokemon(ctx)
    if pokemon:
        text = "\n".join(sorted(pokemon.achievements))
        await ctx.send(text or "Henüz başarın yok. !yemek ve !spor ile başla!")


@bot.command()
async def isim(ctx, *, new_name):
    """Pokémonuna isim verir"""
    pokemon = await find_pokemon(ctx)
    if not pokemon:
        return
    if len(new_name) > 30:
        await ctx.send("İsim en fazla 30 karakter olabilir.")
        return
    pokemon.set_name(new_name)
    await ctx.send(f"Yeni isim: {new_name}")


@bot.command()
async def yardim(ctx):
    """Komutları listeler"""
    lines = [f"!{c.name}: {c.help}" for c in bot.commands]
    await ctx.send("Komutlar:\n" + "\n".join(sorted(lines)))


bot.run(token)