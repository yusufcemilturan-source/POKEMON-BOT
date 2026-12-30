import aiohttp
import asyncio
import random

API = 'https://pokeapi.co/api/v2'

TYPES = {
    'normal': 'normal', 'fire': 'ateş', 'water': 'su', 'electric': 'elektrik',
    'grass': 'çimen', 'ice': 'buz', 'fighting': 'dövüş', 'poison': 'zehir',
    'ground': 'toprak', 'flying': 'uçan', 'psychic': 'psişik', 'bug': 'böcek',
    'rock': 'kaya', 'ghost': 'hayalet', 'dragon': 'ejderha', 'dark': 'karanlık',
    'steel': 'çelik', 'fairy': 'peri'
}


async def fetch_json(url, params=None):
    # Hata olursa botu çökertmek yerine None döndürür
    try:
        timeout = aiohttp.ClientTimeout(total=10)
        async with aiohttp.ClientSession(timeout=timeout) as session:
            async with session.get(url, params=params) as response:
                if response.status != 200:
                    return None
                return await response.json()
    except (aiohttp.ClientError, asyncio.TimeoutError):
        return None


def find_node(node, species_name):
    # Evrim ağacında mevcut türü arar
    if node['species']['name'] == species_name:
        return node
    for child in node['evolves_to']:
        found = find_node(child, species_name)
        if found:
            return found
    return None


class Pokemon:
    pokemons = {}

    def __init__(self, pokemon_trainer):
        self.pokemon_trainer = pokemon_trainer
        self.pokemon_number = random.randint(1, 1000)
        self.shiny = random.random() < 0.05  # %5 ihtimalle parlak
        self.rare = False                    # efsanevi veya mitik
        self.nickname = None
        self.species_name = None
        self.species_url = None
        self.img = None
        self.types = []
        self.base_stats = {}
        self.bonus = {'hp': 0, 'attack': 0, 'defense': 0}
        self.height = 0
        self.weight = 0
        self.level = 1
        self.xp = 0
        self.next_evolution = 5
        self.feed_count = 0
        self.train_count = 0
        self.achievements = set()
        self.loaded = False
        Pokemon.pokemons[pokemon_trainer] = self

    @property
    def name(self):
        return self.nickname or self.species_name

    def stat(self, key):
        return self.base_stats[key] + self.bonus[key]

    def add_bonus(self, hp=0, attack=0, defense=0):
        self.bonus['hp'] += hp
        self.bonus['attack'] += attack
        self.bonus['defense'] += defense

    async def fetch_pokemon(self, number):
        data = await fetch_json(f'{API}/pokemon/{number}')
        if not data:
            return False
        self.pokemon_number = number
        self.species_name = data['species']['name']
        self.species_url = data['species']['url']
        sprites = data['sprites']
        shiny_img = sprites['front_shiny'] if self.shiny else None
        self.img = shiny_img or sprites['front_default']
        self.types = [t['type']['name'] for t in data['types']]
        self.base_stats = {s['stat']['name']: s['base_stat'] for s in data['stats']}
        self.height = data['height'] / 10  # metre
        self.weight = data['weight'] / 10  # kilogram
        return True

    async def load_data(self):
        if self.loaded:
            return True
        if not await self.fetch_pokemon(self.pokemon_number):
            return False
        species = await fetch_json(self.species_url)
        # Aynı anda iki komut gelirse bonus iki kez verilmesin
        if self.loaded:
            return True
        self.loaded = True
        if species and (species['is_legendary'] or species['is_mythical']):
            self.rare = True
            self.add_bonus(hp=50, attack=20, defense=20)
            self.achievements.add('👑 Efsane Avcısı')
        if self.shiny:
            self.add_bonus(hp=30, attack=15, defense=15)
            self.achievements.add('✨ Parlak Koleksiyoncu')
        return True

    async def info(self):
        if not await self.load_data():
            return "Pokémon bilgileri alınamadı, !durum ile tekrar deneyin."
        title = self.name
        if self.shiny:
            title += " ✨ PARLAK"
        if self.rare:
            title += " 👑 NADİR"
        return (f"İsim: {title}\n"
                f"Tür: {', '.join(TYPES.get(t, 'bilinmiyor') for t in self.types)}\n"
                f"Can: {self.stat('hp')}\n"
                f"Saldırı: {self.stat('attack')}\n"
                f"Savunma: {self.stat('defense')}\n"
                f"Boy: {self.height} m\n"
                f"Kilo: {self.weight} kg\n"
                f"Seviye: {self.level} (XP: {self.xp}/{self.level * 20})")

    async def get_img(self):
        await self.load_data()
        return self.img

    def set_name(self, new_name):
        self.nickname = new_name

    async def evolve(self):
        species = await fetch_json(self.species_url)
        if not species or not species.get('evolution_chain'):
            return None
        chain = await fetch_json(species['evolution_chain']['url'])
        if not chain:
            return None
        node = find_node(chain['chain'], self.species_name)
        if not node or not node['evolves_to']:
            return None
        target = random.choice(node['evolves_to'])['species']
        number = int(target['url'].rstrip('/').split('/')[-1])
        old_name = self.name
        if not await self.fetch_pokemon(number):
            return None
        self.achievements.add('🧬 İlk Evrim')
        return f"🎉 {old_name} evrim geçirdi: {self.species_name}!"

    async def gain_xp(self, amount):
        messages = []
        self.xp += amount
        while self.xp >= self.level * 20:
            self.xp -= self.level * 20
            self.level += 1
            self.add_bonus(hp=5, attack=2, defense=2)
            messages.append(f"⬆️ Seviye atladın! Yeni seviye: {self.level}")
        if self.level >= 5:
            self.achievements.add('🏅 Seviye 5')
        if self.level >= 10:
            self.achievements.add('🏆 Seviye 10')
        if self.level >= self.next_evolution:
            evolution = await self.evolve()
            if evolution:
                self.next_evolution += 5
                messages.append(evolution)
        return messages

    async def feed(self):
        if not await self.load_data():
            return "Pokémon bilgileri alınamadı, tekrar deneyin."
        food = random.choice(['elma', 'çilek', 'muz', 'karpuz', 'kiraz'])
        self.add_bonus(hp=10)
        self.feed_count += 1
        if self.feed_count == 10:
            self.achievements.add('🍎 Gurme')
        result = [f"{self.name} {food} yedi! Can: {self.stat('hp')} (+10), +15 XP"]
        result += await self.gain_xp(15)
        return "\n".join(result)

    async def train(self):
        if not await self.load_data():
            return "Pokémon bilgileri alınamadı, tekrar deneyin."
        self.add_bonus(attack=5, defense=5)
        self.train_count += 1
        if self.train_count == 10:
            self.achievements.add('💪 Sporcu')
        result = [f"{self.name} spor yaptı! Saldırı: {self.stat('attack')} (+5), "
                  f"Savunma: {self.stat('defense')} (+5), +30 XP"]
        xp = 30
        if random.random() < 0.05:  # nadir düşüş
            xp += 100
            self.achievements.add('🍬 Şanslı')
            result.append("🍬 NADİR DÜŞÜŞ! Nadir Şeker buldun: +100 XP")
        result += await self.gain_xp(xp)
        return "\n".join(result)

    async def weather_bonus(self, city):
        # İkinci API: Open-Meteo (API anahtarı gerektirmez)
        if not await self.load_data():
            return None
        geo = await fetch_json('https://geocoding-api.open-meteo.com/v1/search',
                               {'name': city, 'count': 1, 'language': 'tr'})
        if not geo or not geo.get('results'):
            return None
        place = geo['results'][0]
        weather = await fetch_json('https://api.open-meteo.com/v1/forecast',
                                   {'latitude': place['latitude'],
                                    'longitude': place['longitude'],
                                    'current': 'temperature_2m,weather_code'})
        if not weather:
            return None
        code = weather['current']['weather_code']
        temp = weather['current']['temperature_2m']
        if code in (71, 73, 75, 77, 85, 86):
            sky, favorites = "karlı ❄️", {'ice'}
        elif code >= 51:
            sky, favorites = "yağışlı 🌧️", {'water', 'electric'}
        elif code <= 1:
            sky, favorites = "açık ☀️", {'fire', 'grass'}
        else:
            sky, favorites = "bulutlu veya sisli ☁️", {'normal', 'flying', 'ghost'}
        match = bool(favorites & set(self.types))
        xp = 50 if match else 10
        result = [f"{place['name']}: {temp}°C, {sky}",
                  f"{'Pokémonun bu havayı çok sevdi!' if match else 'Güzel bir yürüyüş oldu.'} +{xp} XP"]
        result += await self.gain_xp(xp)
        return "\n".join(result)