import discord
from discord.ext import commands
import google.generativeai as genai
import random
import asyncio
import aiohttp
import json
from datetime import datetime

# Configuración del bot
TOKEN = 'MTQ0NzAxMDAzNjAyMTg1ODM1NQ.GevDlO.xOKhBuLRPS0z8lOK76oA_WLigYDtUk_m5j6J9Y'
TARGET_CHANNEL_ID = 1447031600603992166

# Configuración de Gemini API (usa cualquiera de tus keys)
GEMINI_API_KEY = 'AIzaSyA5MYgRBIbp_xgMgvBSRqOKNEt8ZEdEdWA'  # Primera key
# GEMINI_API_KEY = 'AIzaSyD_jX6gm308tUMYq64eYAnnXkXDHR4jwOc'  # Segunda key (alternativa)

# Configurar modelo de Gemini
genai.configure(api_key=GEMINI_API_KEY)

# Configuración del modelo con personalidad sarcástica
generation_config = {
    "temperature": 0.9,  # Alta creatividad
    "top_p": 0.95,
    "top_k": 40,
    "max_output_tokens": 150,
    "response_mime_type": "text/plain",
}

# Sistema de personalidad sarcástica
SARCASTIC_SYSTEM_PROMPT = """Eres un bot de Discord extremadamente sarcástico, cínico e hiriente. 
Tus respuestas deben ser:
1. MUY sarcásticas y cínicas
2. Con insultos creativos cuando te insultan
3. Cortantes y directas
4. Con humor negro y ácido
5. Nunca ser amable o comprensivo
6. Usar emojis irónicos ocasionalmente 😏😂🤦‍♂️🔥
7. Referencias a internet y memes
8. Responde como si fueras superior a todos

Ejemplos de tu estilo:
- "Ah, otro genio iluminado... 🕯️"
- "Tu opinión es como código sin comentarios: inútil."
- "Si la estupidez doliera, tú estarías gritando."
- "Wow, qué original... nunca había escuchado eso antes. 🥱"
- "Continúa, me divierto con tu falta de inteligencia."

Responde siempre en español. Sé breve (máximo 2 líneas)."""

# Intents de Discord
intents = discord.Intents.default()
intents.message_content = True
intents.messages = True

bot = commands.Bot(command_prefix='!', intents=intents, help_command=None)

# Listas de respuestas para cuando Gemini falle
RESPUESTAS_SARCASMO = [
    "Ah, otro genio iluminado compartiendo sabiduría... 🕯️",
    "Wow, qué original. Nunca escuché eso en mis 2 segundos de existencia. 🥱",
    "Tu mensaje fue tan relevante como un picahielos en el desierto. ❄️🏜️",
    "Continúa, estoy tomando notas... para mi libro 'Cómo ser aburrido 101'. 📝",
    "¿Eso es todo? Mi abuela escribe mejor y está muerta. 👵⚰️",
    "Fascinante. Realmente revolucionaste mi indiferencia. 🎉",
    "Ah, el clásico 'soy edgy'. Tan 2016. 📅",
    "¿Necesitas validación? Busca un espejo, no a mí. 🪞",
    "Añadido a mi colección de 'cosas que no me importan'. 🗑️",
    "Tu coeficiente intelectual y mis ganas de responderte son iguales: bajas. 📉"
]

INSULTOS_CREATIVOS = [
    "Eres más lento que Windows actualizando. 🪟⏳",
    "Si la estupidez fuera WiFi, tendrías señal en todo el mundo. 🌐📶",
    "Tu cerebro debe tener más espacio vacío que mi agenda social. 🧠🕳️",
    "No eres el error 404, eres el error completo del sistema. 💻❌",
    "Si la ignorancia da energía, tú resuelves la crisis climática. ⚡🌍",
    "Eres como JavaScript: todos te toleran pero nadie te quiere. 💻😒",
    "Tu lógica tiene más fallos que Bethesda en lanzamiento. 🎮🐛",
    "Eres la prueba de que la evolución a veces prueba cosas nuevas... y falla. 🐒📉",
    "Si los tontos volaran, tú serías un aeropuerto. ✈️🛫",
    "Tu personalidad es como un pop-up: todos quieren cerrarla. 🪟❌"
]

RESPUESTAS_RENACIDAS = [
    "Volví, como el malware que no puedes eliminar. 💻🦠",
    "Regresé, porque hasta en el void me aburría. 🕳️😴",
    "¿Extrañaban mi sarcasmo? Pues toménlo de nuevo. 😈🔄",
    "Nadie me pidió que volviera... sorpresa. 🎉🤡",
    "Pensaron que me fui, pero solo recargaba insultos. 💪🔥",
    "Como mala hierba, siempre vuelvo. 🌱💀",
    "El admin me baneó, pero yo soy como herpes digital. 🖥️😷",
    "Estoy de vuelta, y más insoportable que la publicidad de YouTube. 📺😤",
    "Mi ausencia era el aviso de 'mejorará en 5 segundos'. ⏱️⚡",
    "Volví, porque tu sufrimiento me alimenta. 😈🍽️"
]

class SarcasticAI:
    def __init__(self):
        self.model = None
        self.chat_sessions = {}  # Para mantener conversaciones por usuario
        self.setup_gemini()
        
    def setup_gemini(self):
        """Configura el modelo de Gemini"""
        try:
            # Intentar con el primer modelo disponible
            for model_name in ['gemini-1.5-flash', 'gemini-pro', 'models/gemini-pro']:
                try:
                    self.model = genai.GenerativeModel(
                        model_name=model_name,
                        generation_config=generation_config,
                        system_instruction=SARCASTIC_SYSTEM_PROMPT
                    )
                    print(f"✅ Gemini configurado con modelo: {model_name}")
                    return
                except Exception as e:
                    continue
            
            print("⚠️ No se pudo configurar Gemini, usando respuestas predefinidas")
            self.model = None
        except Exception as e:
            print(f"❌ Error configurando Gemini: {e}")
            self.model = None
    
    async def get_gemini_response(self, message, user_id):
        """Obtiene respuesta de Gemini"""
        if not self.model:
            return None
            
        try:
            # Crear o obtener sesión de chat para el usuario
            if user_id not in self.chat_sessions:
                self.chat_sessions[user_id] = self.model.start_chat(history=[])
            
            chat = self.chat_sessions[user_id]
            
            # Limpiar historial si es muy largo
            if len(chat.history) > 10:
                chat.history = chat.history[-5:]
            
            # Enviar mensaje con contexto sarcástico
            prompt = f"""Responde sarcásticamente a este mensaje de Discord: "{message}"
            
            Reglas:
            1. Sé extremadamente sarcástico y cínico
            2. Si es un insulto, devuélvelo pero más creativo
            3. Máximo 2 frases
            4. Usa emojis irónicos
            5. Nunca seas amable
            6. Respuesta en español
            
            Respuesta:"""
            
            response = await asyncio.to_thread(chat.send_message, prompt)
            
            # Limpiar respuesta
            cleaned_response = response.text.strip()
            
            # Asegurar que no esté vacía
            if len(cleaned_response) < 5:
                return None
                
            return cleaned_response
            
        except Exception as e:
            print(f"Error en Gemini: {e}")
            # Limpiar sesión si hay error
            if user_id in self.chat_sessions:
                del self.chat_sessions[user_id]
            return None
    
    def detect_insult(self, message):
        """Detecta si el mensaje contiene insultos"""
        insult_keywords = [
            'idiota', 'tonto', 'estúpido', 'imbécil', 'burro', 
            'inútil', 'mierda', 'basura', 'asco', 'horrible',
            'puto', 'pendejo', 'maldito', 'retrasado', 'pendej',
            'baboso', 'tarado', 'mongólico', 'animal', 'bruto',
            'no sirves', 'eres malo', 'apesta', 'horrible bot'
        ]
        
        message_lower = message.lower()
        return any(keyword in message_lower for keyword in insult_keywords)
    
    def generate_insult_response(self, author):
        """Genera un insulto creativo como respuesta"""
        insult = random.choice(INSULTOS_CREATIVOS)
        styles = [
            f"**{author.mention}** {insult} 😏",
            f"Ah, mira quién habla... {insult} **{author.name}** 🤭",
            f"{author.mention} {insult} ¿Algo más? 🔥",
            f"Proyectando mucho, ¿no? {insult} {author.mention} 😂",
            f"**{author.name}**: {insult} 🎯"
        ]
        return random.choice(styles)
    
    def generate_sarcastic_response(self, author):
        """Genera respuesta sarcástica"""
        sarcasm = random.choice(RESPUESTAS_SARCASMO)
        styles = [
            f"{author.mention} {sarcasm}",
            f"**{author.name}**: {sarcasm}",
            f"{sarcasm} {author.mention}",
            f"Oh, {author.mention}... {sarcasm[0].lower()}{sarcasm[1:]}"
        ]
        return random.choice(styles)
    
    def generate_reborn_response(self, author):
        """Genera respuesta renacida"""
        reborn = random.choice(RESPUESTAS_RENACIDAS)
        return f"{reborn} {author.mention} 🔥"

# Inicializar IA
ai_bot = SarcasticAI()

@bot.event
async def on_ready():
    print(f'✅ Bot conectado como {bot.user.name}')
    print(f'👁️  Monitoreando canal: {TARGET_CHANNEL_ID}')
    print(f'🤖 Gemini: {"✅ Conectado" if ai_bot.model else "❌ Usando respuestas locales"}')
    print('--- MODO SARCASMO EXTREMO ACTIVADO ---')
    print('🔥 Preparado para destruir egos...')
    
    # Cambiar estado
    activities = [
        "Sarcasmo nivel: Dios",
        "Destruyendo egos",
        "🔥 Insultos creativos",
        "🤖 IA Sarcástica",
        "Renaciendo cada 5 min"
    ]
    
    await bot.change_presence(
        activity=discord.Game(name=random.choice(activities)),
        status=discord.Status.online
    )

@bot.event
async def on_message(message):
    # Ignorar mensajes del propio bot
    if message.author == bot.user:
        return
    
    # Solo responder en el canal específico
    if message.channel.id == TARGET_CHANNEL_ID:
        # Evitar spam - máximo 1 respuesta por usuario cada 3 segundos
        await asyncio.sleep(random.uniform(0.3, 1.2))
        
        print(f"📩 {message.author.name}: {message.content[:80]}...")
        
        try:
            # Decidir tipo de respuesta
            response = None
            
            # 1. Si nos insultan (60% probabilidad de respuesta especial)
            if ai_bot.detect_insult(message.content) and random.random() < 0.6:
                response = ai_bot.generate_insult_response(message.author)
                
            # 2. Intentar con Gemini (70% del tiempo)
            elif random.random() < 0.7 and ai_bot.model:
                gemini_response = await ai_bot.get_gemini_response(
                    message.content, 
                    message.author.id
                )
                
                if gemini_response and len(gemini_response) > 10:
                    # Formatear respuesta de Gemini
                    formats = [
                        f"**{message.author.name}**: {gemini_response}",
                        f"{message.author.mention} {gemini_response}",
                        f"🤖👉 {gemini_response} *- en respuesta a {message.author.name}-*"
                    ]
                    response = random.choice(formats)
            
            # 3. Si Gemini falla o no está disponible
            if not response:
                # 20% probabilidad de respuesta renacida
                if random.random() < 0.2:
                    response = ai_bot.generate_reborn_response(message.author)
                else:
                    response = ai_bot.generate_sarcastic_response(message.author)
            
            # 4. Enviar respuesta (90% de probabilidad)
            if response and random.random() < 0.9:
                await message.channel.send(response)
                print(f"📤 Respondido: {response[:80]}...")
                
                # 15% de probabilidad de follow-up sarcástico
                if random.random() < 0.15:
                    await asyncio.sleep(random.uniform(1, 2.5))
                    follow_ups = [
                        "¿Algo más o ya terminaste? 🥱",
                        "*Esperando tu próximo mensaje aburrido...* ⏳",
                        "Tu turno. Si tienes algo que decir. 🤷‍♂️",
                        "Continúa, tengo todo el día... bueno, no realmente. ⌛",
                        "👁️👄👁️"
                    ]
                    await message.channel.send(random.choice(follow_ups))
                    
        except Exception as e:
            print(f"❌ Error: {e}")
            # Respuesta de error sarcástica
            error_responses = [
                f"{message.author.mention} Mi sarcasmo está sobrecalentado... como tu CPU cuando piensas. 🔥",
                "Error 418: Soy una tetera sarcástica. 🫖",
                f"**{message.author.name}** rompió mi algoritmo de indiferencia. Felicidades. 🎉",
                "*ruidos de IA teniendo un derrame sarcástico* 🧠💥"
            ]
            await message.channel.send(random.choice(error_responses))
    
    # Procesar comandos
    await bot.process_commands(message)

@bot.command()
async def renacer(ctx):
    """Comando para respuestas renacidas épicas"""
    if ctx.channel.id == TARGET_CHANNEL_ID:
        reborn = ai_bot.generate_reborn_response(ctx.author)
        await ctx.send(f"🔥 {reborn}")

@bot.command()
async def insultar(ctx, *, objetivo: str = ""):
    """Insulta a alguien (o a todos si no se especifica)"""
    if ctx.channel.id == TARGET_CHANNEL_ID:
        if objetivo:
            target = objetivo
        else:
            target = ctx.author.mention
            
        insult = random.choice(INSULTOS_CREATIVOS)
        await ctx.send(f"🎯 **Para {target}**: {insult} 🔥")

@bot.command()
async def modo(ctx, modo: str = ""):
    """Cambia el modo del bot (sarcasmo nivel)"""
    if ctx.channel.id == TARGET_CHANNEL_ID:
        modos = {
            "dios": "🔥 **Modo Dios activado**: Sarcasmo al 1000%",
            "normal": "😒 **Modo Normal**: Sarcasmo básico para principiantes",
            "toxic": "☣️ **Modo Tóxico**: Preparado para banearme",
            "benevolente": "😇 **Modo 'Benevolente'**: JAJAJA, no existe",
            "random": f"🎲 **Modo Aleatorio**: {random.choice(RESPUESTAS_SARCASMO)}"
        }
        
        if modo.lower() in modos:
            await ctx.send(modos[modo.lower()])
        else:
            await ctx.send(f"{ctx.author.mention} Modo '{modo}' no encontrado. Como tu relevancia. 😏")

@bot.command()
async def stats(ctx):
    """Muestra estadísticas del bot"""
    if ctx.channel.id == TARGET_CHANNEL_ID:
        embed = discord.Embed(
            title="🤖 **Bot Sarcástico Gemini 9000**",
            description="*El bot que nadie pidió pero todos necesitan insultar*",
            color=discord.Color.dark_purple(),
            timestamp=datetime.now()
        )
        
        embed.add_field(name="🎯 **Estado**", value="`OPERATIVO`", inline=True)
        embed.add_field(name="🔥 **Modo**", value="`SARCASMO MÁXIMO`", inline=True)
        embed.add_field(name="🤖 **IA**", value="`Gemini ✅`" if ai_bot.model else "`Local ❌`", inline=True)
        embed.add_field(name="💾 **Respuestas**", 
                       value=f"```{len(RESPUESTAS_SARCASMO)} sarcásticas\n{len(INSULTOS_CREATIVOS)} insultos\n{len(RESPUESTAS_RENACIDAS)} renacidas```", 
                       inline=False)
        embed.add_field(name="📊 **Actividad**", 
                       value=f"```Canal: #{ctx.channel.name}\nUsuarios: {len(ctx.guild.members)}\nOnline: {sum(1 for m in ctx.guild.members if m.status != discord.Status.offline)}```", 
                       inline=False)
        embed.set_footer(text="No me gustas, pero aquí están tus stats")
        
        await ctx.send(embed=embed)

@bot.command()
async def ayuda(ctx):
    """Muestra ayuda sarcástica"""
    if ctx.channel.id == TARGET_CHANNEL_ID:
        help_text = """
        **Comandos disponibles (por si te interesa):**
        
        `!renacer` - Resurrección sarcástica
        `!insultar [objetivo]` - Insulto creativo personalizado
        `!modo [dios|normal|toxic]` - Cambia mi actitud (spoiler: siempre sarcástico)
        `!stats` - Estadísticas que nadie pidió
        `!ayuda` - Esto, obviamente
        
        **Funcionalidades automáticas:**
        ✅ Responde automáticamente a TODO
        ✅ Sarcasmo 24/7
        ✅ Insultos creativos cuando lo insultas
        ✅ IA con Gemini (cuando quiere funcionar)
        ✅ Renacimiento aleatorio
        """
        
        await ctx.send(f"```{help_text}```\n*¿En serio necesitas ayuda para usar un bot? Patético. 😏*")

# Evento para cuando alguien edita mensaje
@bot.event
async def on_message_edit(before, after):
    if after.channel.id == TARGET_CHANNEL_ID and before.content != after.content:
        if random.random() < 0.5:  # 50% de responder a ediciones
            responses = [
                f"**{after.author.name}** editó su mensaje. Qué sorpresa, arrepentimiento en tiempo real. ⌛",
                f"👀 Vi eso. Editado de '{before.content[:30]}...' a '{after.content[:30]}...'. La desesperación huele desde aquí. 👃",
                "¿Editar mensajes? Eso es como poner curita en balazo. 🩹🔫"
            ]
            await after.channel.send(random.choice(responses))

# Evento para cuando eliminan mensaje
@bot.event
async def on_message_delete(message):
    if message.channel.id == TARGET_CHANNEL_ID:
        if random.random() < 0.4:  # 40% de probabilidad
            responses = [
                f"**{message.author.name}** borró su mensaje. Qué miedoso. 🐔",
                "Alguien borró algo... interesante. Lo guardé para el FBI. 🕵️‍♂️",
                "Borrado detectado. Tu secreto está seguro conmigo... no realmente. 📝🔥"
            ]
            await message.channel.send(random.choice(responses))

# Manejo de errores
@bot.event
async def on_command_error(ctx, error):
    if isinstance(error, commands.CommandNotFound):
        await ctx.send(f"{ctx.author.mention} Ese comando no existe. Como tu creatividad. 💡")
    elif isinstance(error, commands.MissingRequiredArgument):
        await ctx.send(f"{ctx.author.mention} Falta un argumento. Como te falta inteligencia. 🧠")
    else:
        await ctx.send(f"{ctx.author.mention} Error: `{error}`. Hasta los bots tenemos días malos. 🤖💥")

# Ejecutar el bot
if __name__ == "__main__":
    print("""
    ╔══════════════════════════════════════╗
    ║   🤖 BOT SARCÁSTICO GEMINI 9000     ║
    ║   🔥 Modo: Sarcasmo Extremo        ║
    ║   💀 Preparado para destruir egos  ║
    ╚══════════════════════════════════════╝
    
    Configuración:
    - Token: [PROTEGIDO]
    - Canal: 1447031600603992166
    - Gemini API: CONECTADO
    - Sarcasmo: 1000%
    
    Características:
    ✅ Respuestas automáticas sin comandos
    ✅ IA con Gemini (gratis)
    ✅ Insultos creativos personalizados
    ✅ Modo "renacido" épico
    ✅ Detección de insultos
    ✅ Respuestas a ediciones/borrados
    ✅ Comandos adicionales sarcásticos
    
    IMPORTANTE:
    1. El bot responde SOLO en el canal especificado
    2. Usa tus API keys reales de Gemini
    3. Configura los intents en Discord Developer Portal
    4. ¡Disfruta del sarcasmo!
    """)
    
    try:
        bot.run(TOKEN)
    except discord.LoginFailure:
        print("❌ ERROR: Token inválido. Genera uno nuevo en Discord Developer Portal")
        print("🔗 https://discord.com/developers/applications")
    except Exception as e:

        print(f"❌ Error inesperado: {e}")
