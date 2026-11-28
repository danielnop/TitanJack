"""Launcher interface translations.

Source strings are English and double as lookup keys; a missing translation
falls back to English. This is intentional localization content.
"""

from __future__ import annotations

import locale
import os

UI_LANGUAGES = [
    # (code, native name)
    ("en", "English"),
    ("es", "Español"),
    ("pt_br", "Português (Brasil)"),
]

_current = "en"


def set_language(code: str) -> None:
    global _current
    _current = code if code in _TRANSLATIONS or code == "en" else "en"


def current_language() -> str:
    return _current


def system_language() -> str:
    raw = os.environ.get("LC_ALL") or os.environ.get("LC_MESSAGES") or os.environ.get("LANG")
    if not raw:
        try:
            raw = locale.getlocale()[0] or ""
        except ValueError:
            raw = ""
    raw = raw.lower()
    if raw.startswith("es"):
        return "es"
    if raw.startswith("pt"):
        return "pt_br"
    return "en"


def _(text: str) -> str:
    table = _TRANSLATIONS.get(_current)
    if not table:
        return text
    return table.get(text, text)


_ES = {
    # Navigation / window
    "Overview": "Resumen",
    "Game Settings": "Ajustes",
    "Launch Options": "Opciones",
    "Languages": "Idiomas",
    "Library": "Biblioteca",
    "Library Folder": "Carpeta de la biblioteca",
    "About TitanJack": "Acerca de TitanJack",
    "Main menu": "Menú principal",
    "More actions": "Más acciones",
    # Overview
    "SET UP": "INSTALAR",
    "PLAY": "JUGAR",
    "STOP": "DETENER",
    "BUILD RUNTIME": "COMPILAR RUNTIME",
    "COMING SOON": "PRÓXIMAMENTE",
    "IN DEVELOPMENT": "EN DESARROLLO",
    "PLAYING": "JUGANDO",
    "NOT INSTALLED": "NO INSTALADO",
    "RUNTIME MISSING": "FALTA EL RUNTIME",
    "Running": "En ejecución",
    "Requires your Xbox 360 ISO": "Requiere tu ISO de Xbox 360",
    "Verify game files": "Verificar archivos del juego",
    "Open game folder": "Abrir carpeta del juego",
    "Open saves folder": "Abrir carpeta de partidas",
    "View last log": "Ver último log",
    "Remove from library": "Quitar de la biblioteca",
    "Working": "Trabajando",
    "Cancel": "Cancelar",
    "Details": "Detalles",
    "Starting": "Iniciando",
    "Time played": "Tiempo jugado",
    "Last played": "Última sesión",
    "Runtime": "Runtime",
    "Build": "Compilación",
    "Compiled": "Compilado",
    "Not built": "Sin compilar",
    "Installation": "Instalación",
    "Location": "Ubicación",
    "Saves": "Partidas guardadas",
    "Not installed": "No instalado",
    "Installed": "Instalado",
    "Playing": "Jugando",
    "Working...": "Trabajando...",
    "In development": "En desarrollo",
    "This title is not playable yet. Follow the project for updates.":
        "Este juego todavía no es jugable. Sigue el proyecto para enterarte de las novedades.",
    # Game settings
    "Display": "Pantalla",
    "Display mode": "Modo de pantalla",
    "Windowed": "Ventana",
    "Fullscreen": "Pantalla completa",
    "Aspect ratio": "Relación de aspecto",
    "16:9 (native)": "16:9 (nativa)",
    "21:9 Ultrawide": "21:9 Ultrapanorámica",
    "32:9 Super ultrawide": "32:9 Superpanorámica",
    "Internal resolution": "Resolución interna",
    "Native 720p (1x)": "720p nativa (1x)",
    "VSync": "Sincronización vertical",
    "Graphics": "Gráficos",
    "Anti-aliasing": "Suavizado de bordes",
    "Off": "Desactivado",
    "Texture filtering": "Filtrado de texturas",
    "Game default": "Predeterminado del juego",
    "Frame rate": "Fotogramas por segundo",
    "30 FPS (original)": "30 FPS (original)",
    "30+ FPS (experimental)": "30+ FPS (experimental)",
    "30+ FPS is experimental and may affect timing.":
        "30+ FPS es experimental y puede alterar la velocidad del juego.",
    "Diagnostics": "Diagnóstico",
    "Write runtime log": "Guardar log del runtime",
    "Restore defaults": "Restaurar valores predeterminados",
    "Settings restored to defaults": "Ajustes restaurados",
    # Launch options
    "Performance tools": "Herramientas de rendimiento",
    "Wrap the runtime with tools installed on this system.":
        "Ejecuta el runtime con herramientas instaladas en este sistema.",
    "Feral GameMode": "Feral GameMode",
    "MangoHud overlay": "Overlay de MangoHud",
    "Asks the system to optimise CPU and GPU for gaming":
        "Pide al sistema que optimice la CPU y la GPU para jugar",
    "Shows FPS, frame time and hardware usage":
        "Muestra FPS, tiempo de fotograma y uso del hardware",
    "{tool} is not installed": "{tool} no está instalado",
    "Advanced": "Avanzado",
    "Extra runtime arguments": "Argumentos extra del runtime",
    "Environment variables (one KEY=VALUE per line)":
        "Variables de entorno (una CLAVE=VALOR por línea)",
    "On Linux the runtime is compiled locally from your own default.xex; no game code is downloaded.":
        "En Linux el runtime se compila en tu equipo a partir de tu propio default.xex; "
        "no se descarga código del juego.",
    "Native runtime": "Runtime nativo",
    "Rebuild": "Recompilar",
    "Not built yet": "Aún sin compilar",
    "Recompilation toolchain": "Herramientas de recompilación",
    "Ready": "Listas",
    "Will be prepared on first build": "Se prepararán en la primera compilación",
    # Languages page
    "Launcher language": "Idioma del launcher",
    "Language used by this launcher's menus and messages.":
        "Idioma de los menús y mensajes de este launcher.",
    "Game language": "Idioma del juego",
    "Voices, subtitles and menus inside the game. The first six come from your disc.":
        "Voces, subtítulos y menús dentro del juego. Los seis primeros vienen en tu disco.",
    "From your disc": "Incluido en tu disco",
    "Text translation by the MojoRecomp Localization Pack (English voices)":
        "Traducción de textos del MojoRecomp Localization Pack (voces en inglés)",
    "Localization Pack": "Localization Pack",
    "Optional community translations that are layered over the original game files.":
        "Traducciones opcionales de la comunidad que se superponen a los archivos originales.",
    "Pack folder": "Carpeta del paquete",
    "Not selected": "No seleccionada",
    "Choose": "Elegir",
    "Clear": "Quitar",
    "Choose the Localization Pack folder first": "Primero elige la carpeta del Localization Pack",
    "Select Localization Pack folder": "Selecciona la carpeta del Localization Pack",
    "Language changed": "Idioma cambiado",
    "Game language set to {name}": "Idioma del juego: {name}",
    # Dialogs
    "Set up {name}": "Instalar {name}",
    "Install from your Xbox 360 disc image, or use a folder you already extracted. The ISO is only read, never modified.":
        "Instala desde la imagen de disco de Xbox 360 o usa una carpeta que ya hayas extraído. "
        "La ISO solo se lee, nunca se modifica.",
    "Use Extracted Folder": "Usar carpeta extraída",
    "Install from ISO": "Instalar desde ISO",
    "Select Xbox 360 ISO": "Selecciona la ISO de Xbox 360",
    "Xbox 360 disc image (*.iso)": "Imagen de disco de Xbox 360 (*.iso)",
    "Select extracted game folder": "Selecciona la carpeta del juego extraído",
    "Installing from ISO": "Instalando desde la ISO",
    "Checking game folder": "Comprobando la carpeta del juego",
    "{name} is installed": "{name} está instalado",
    "Game not installed": "Juego no instalado",
    "Set up the game before building the runtime.": "Instala el juego antes de compilar el runtime.",
    "Building native runtime": "Compilando el runtime nativo",
    "Runtime built": "Runtime compilado",
    "Verifying game files": "Verificando archivos del juego",
    "Some files are damaged": "Hay archivos dañados",
    "All game files verified": "Todos los archivos del juego son correctos",
    "Could not start the game": "No se pudo iniciar el juego",
    "The game closed unexpectedly": "El juego se cerró inesperadamente",
    "Exit code {code}. Check the log for details.":
        "Código de salida {code}. Revisa el log para más detalles.",
    "View Log": "Ver log",
    "Remove from library?": "¿Quitar de la biblioteca?",
    "The launcher forgets this installation. Game files on disk and your saves are kept.":
        "El launcher olvida esta instalación. Los archivos del juego y tus partidas se conservan.",
    "Remove": "Quitar",
    "Operation did not complete": "La operación no se completó",
    "Cancelled": "Cancelado",
    "OK": "Aceptar",
    "Choose your game language": "Elige el idioma del juego",
    "You can change it later in Languages.": "Puedes cambiarlo más tarde en Idiomas.",
    "Play": "Jugar",
    "No log yet": "Todavía no hay log",
    "Play the game once with logging enabled.": "Juega una vez con el log activado.",
    "[...] showing the last 3000 lines": "[...] mostrando las últimas 3000 líneas",
    "Open log folder": "Abrir carpeta de logs",
    "Copy to clipboard": "Copiar al portapapeles",
    "Log copied": "Log copiado",
    "Game library": "Biblioteca de juegos",
    "New installations from an ISO are extracted here. Saves are stored separately and are never moved.":
        "Las instalaciones desde ISO se extraen aquí. Las partidas se guardan aparte y nunca se mueven.",
    "Folder": "Carpeta",
    "Change": "Cambiar",
    "Choose library folder": "Elige la carpeta de la biblioteca",
    "Data locations": "Ubicación de los datos",
    "Logs": "Logs",
    "A game is still running": "Hay un juego en ejecución",
    "Closing the launcher keeps the game running, but its play time for this session will not be recorded.":
        "Si cierras el launcher el juego seguirá abierto, pero no se registrará el tiempo de esta sesión.",
    "Keep Launcher Open": "Mantener abierto",
    "Close Anyway": "Cerrar igualmente",
    "Native Linux launcher for the MojoRecomp ports. You must provide your own legally obtained Xbox 360 game.":
        "Launcher nativo de Linux para los ports de MojoRecomp. Debes aportar tu propia copia "
        "legal del juego de Xbox 360.",
    # Backend progress and errors
    "Missing {name}": "Falta {name}",
    "{path}: unexpected size": "{path}: tamaño inesperado",
    "Verifying {path}": "Verificando {path}",
    "{path}: SHA-256 mismatch": "{path}: la suma SHA-256 no coincide",
    "extract-xiso is not built yet. Build the runtime toolchain first.":
        "extract-xiso aún no está compilado. Compila primero las herramientas.",
    "Destination folder is not empty: {path}": "La carpeta de destino no está vacía: {path}",
    "Reading ISO": "Leyendo la ISO",
    "This ISO does not look like {name}": "Esta ISO no parece ser de {name}",
    "Extracting {name}": "Extrayendo {name}",
    "Verifying files": "Verificando archivos",
    "Verification failed: {problems}": "La verificación falló: {problems}",
    "Preparing build toolchain": "Preparando las herramientas de compilación",
    "Recompiling game code and runtime": "Recompilando el código del juego y el runtime",
    "Building runtime": "Compilando el runtime",
    "Translating PowerPC code ({pct}%)": "Traduciendo código PowerPC ({pct}%)",
    "Runtime ready": "Runtime listo",
    "The Localization Pack folder is missing: {path}": "No se encuentra la carpeta del Localization Pack: {path}",
    "Never": "Nunca",
    "Less than a minute": "Menos de un minuto",
    "Just now": "Hace un momento",
    "{n} min ago": "Hace {n} min",
    "{n} h ago": "Hace {n} h",
    "Yesterday": "Ayer",
    "TitanJack was added to your applications menu": "TitanJack se añadió a tu menú de aplicaciones",
    "Applications menu entry updated": "Entrada del menú de aplicaciones actualizada",
    "Desktop": "Escritorio",
    "Show in applications menu": "Mostrar en el menú de aplicaciones",
    "Optimize for this CPU (experimental)": "Optimizar para esta CPU (experimental)",
    "Compiles with every instruction your processor supports (AVX2, FMA...). The gain is usually small and the runtime will not run on other PCs. Rebuild to apply.":
        "Compila con todas las instrucciones que admite tu procesador (AVX2, FMA...). La mejora suele ser pequeña y el runtime no funcionará en otros PC. Recompila para aplicarlo.",
    "Rebuild the runtime to apply this change": "Recompila el runtime para aplicar el cambio",
    "Optimized for this CPU": "Optimizado para esta CPU",
    "Generic x86-64 build": "Compilación genérica x86-64",
}

_PT = {
    "Overview": "Visão geral",
    "Game Settings": "Configurações",
    "Launch Options": "Opções",
    "Languages": "Idiomas",
    "Library": "Biblioteca",
    "Library Folder": "Pasta da biblioteca",
    "About TitanJack": "Sobre o TitanJack",
    "Main menu": "Menu principal",
    "More actions": "Mais ações",
    "SET UP": "INSTALAR",
    "PLAY": "JOGAR",
    "STOP": "PARAR",
    "BUILD RUNTIME": "COMPILAR RUNTIME",
    "COMING SOON": "EM BREVE",
    "IN DEVELOPMENT": "EM DESENVOLVIMENTO",
    "PLAYING": "JOGANDO",
    "NOT INSTALLED": "NÃO INSTALADO",
    "RUNTIME MISSING": "RUNTIME AUSENTE",
    "Running": "Em execução",
    "Requires your Xbox 360 ISO": "Requer a sua ISO de Xbox 360",
    "Verify game files": "Verificar arquivos do jogo",
    "Open game folder": "Abrir pasta do jogo",
    "Open saves folder": "Abrir pasta de saves",
    "View last log": "Ver último log",
    "Remove from library": "Remover da biblioteca",
    "Working": "Processando",
    "Cancel": "Cancelar",
    "Details": "Detalhes",
    "Starting": "Iniciando",
    "Time played": "Tempo jogado",
    "Last played": "Última sessão",
    "Build": "Compilação",
    "Compiled": "Compilado",
    "Not built": "Não compilado",
    "Installation": "Instalação",
    "Location": "Local",
    "Saves": "Saves",
    "Not installed": "Não instalado",
    "Installed": "Instalado",
    "Playing": "Jogando",
    "Working...": "Processando...",
    "In development": "Em desenvolvimento",
    "This title is not playable yet. Follow the project for updates.":
        "Este jogo ainda não é jogável. Acompanhe o projeto para novidades.",
    "Display": "Tela",
    "Display mode": "Modo de exibição",
    "Windowed": "Janela",
    "Fullscreen": "Tela cheia",
    "Aspect ratio": "Proporção",
    "16:9 (native)": "16:9 (nativa)",
    "Internal resolution": "Resolução interna",
    "Native 720p (1x)": "720p nativa (1x)",
    "VSync": "VSync",
    "Graphics": "Gráficos",
    "Anti-aliasing": "Anti-aliasing",
    "Off": "Desligado",
    "Texture filtering": "Filtragem de texturas",
    "Game default": "Padrão do jogo",
    "Frame rate": "Taxa de quadros",
    "30+ FPS is experimental and may affect timing.":
        "30+ FPS é experimental e pode afetar a velocidade do jogo.",
    "Diagnostics": "Diagnóstico",
    "Write runtime log": "Gravar log do runtime",
    "Restore defaults": "Restaurar padrões",
    "Settings restored to defaults": "Configurações restauradas",
    "Performance tools": "Ferramentas de desempenho",
    "Wrap the runtime with tools installed on this system.":
        "Executa o runtime com ferramentas instaladas neste sistema.",
    "Asks the system to optimise CPU and GPU for gaming":
        "Pede ao sistema para otimizar CPU e GPU para jogos",
    "Shows FPS, frame time and hardware usage": "Mostra FPS, tempo de quadro e uso do hardware",
    "{tool} is not installed": "{tool} não está instalado",
    "Advanced": "Avançado",
    "Extra runtime arguments": "Argumentos extras do runtime",
    "Environment variables (one KEY=VALUE per line)":
        "Variáveis de ambiente (uma CHAVE=VALOR por linha)",
    "On Linux the runtime is compiled locally from your own default.xex; no game code is downloaded.":
        "No Linux o runtime é compilado localmente a partir do seu próprio default.xex; "
        "nenhum código do jogo é baixado.",
    "Native runtime": "Runtime nativo",
    "Rebuild": "Recompilar",
    "Not built yet": "Ainda não compilado",
    "Recompilation toolchain": "Ferramentas de recompilação",
    "Ready": "Prontas",
    "Will be prepared on first build": "Serão preparadas na primeira compilação",
    "Launcher language": "Idioma do launcher",
    "Language used by this launcher's menus and messages.":
        "Idioma dos menus e mensagens deste launcher.",
    "Game language": "Idioma do jogo",
    "Voices, subtitles and menus inside the game. The first six come from your disc.":
        "Vozes, legendas e menus dentro do jogo. Os seis primeiros vêm no seu disco.",
    "From your disc": "Incluído no seu disco",
    "Text translation by the MojoRecomp Localization Pack (English voices)":
        "Tradução de textos do MojoRecomp Localization Pack (vozes em inglês)",
    "Optional community translations that are layered over the original game files.":
        "Traduções opcionais da comunidade aplicadas sobre os arquivos originais.",
    "Pack folder": "Pasta do pacote",
    "Not selected": "Não selecionada",
    "Choose": "Escolher",
    "Clear": "Limpar",
    "Choose the Localization Pack folder first": "Escolha primeiro a pasta do Localization Pack",
    "Select Localization Pack folder": "Selecione a pasta do Localization Pack",
    "Language changed": "Idioma alterado",
    "Game language set to {name}": "Idioma do jogo: {name}",
    "Set up {name}": "Instalar {name}",
    "Install from your Xbox 360 disc image, or use a folder you already extracted. The ISO is only read, never modified.":
        "Instale a partir da imagem de disco do Xbox 360 ou use uma pasta já extraída. "
        "A ISO é apenas lida, nunca modificada.",
    "Use Extracted Folder": "Usar pasta extraída",
    "Install from ISO": "Instalar da ISO",
    "Select Xbox 360 ISO": "Selecione a ISO do Xbox 360",
    "Xbox 360 disc image (*.iso)": "Imagem de disco do Xbox 360 (*.iso)",
    "Select extracted game folder": "Selecione a pasta do jogo extraído",
    "Installing from ISO": "Instalando a partir da ISO",
    "Checking game folder": "Verificando a pasta do jogo",
    "{name} is installed": "{name} está instalado",
    "Game not installed": "Jogo não instalado",
    "Set up the game before building the runtime.": "Instale o jogo antes de compilar o runtime.",
    "Building native runtime": "Compilando o runtime nativo",
    "Runtime built": "Runtime compilado",
    "Verifying game files": "Verificando arquivos do jogo",
    "Some files are damaged": "Alguns arquivos estão danificados",
    "All game files verified": "Todos os arquivos do jogo estão corretos",
    "Could not start the game": "Não foi possível iniciar o jogo",
    "The game closed unexpectedly": "O jogo fechou inesperadamente",
    "Exit code {code}. Check the log for details.":
        "Código de saída {code}. Verifique o log para mais detalhes.",
    "View Log": "Ver log",
    "Remove from library?": "Remover da biblioteca?",
    "The launcher forgets this installation. Game files on disk and your saves are kept.":
        "O launcher esquece esta instalação. Os arquivos do jogo e seus saves são mantidos.",
    "Remove": "Remover",
    "Operation did not complete": "A operação não foi concluída",
    "Cancelled": "Cancelado",
    "Choose your game language": "Escolha o idioma do jogo",
    "You can change it later in Languages.": "Você pode alterá-lo depois em Idiomas.",
    "Play": "Jogar",
    "No log yet": "Ainda não há log",
    "Play the game once with logging enabled.": "Jogue uma vez com o log ativado.",
    "[...] showing the last 3000 lines": "[...] mostrando as últimas 3000 linhas",
    "Open log folder": "Abrir pasta de logs",
    "Copy to clipboard": "Copiar para a área de transferência",
    "Log copied": "Log copiado",
    "Game library": "Biblioteca de jogos",
    "New installations from an ISO are extracted here. Saves are stored separately and are never moved.":
        "Instalações a partir de ISO são extraídas aqui. Os saves ficam separados e nunca são movidos.",
    "Folder": "Pasta",
    "Change": "Alterar",
    "Choose library folder": "Escolha a pasta da biblioteca",
    "Data locations": "Locais dos dados",
    "Game settings": "Configurações do jogo",
    "A game is still running": "Um jogo ainda está em execução",
    "Closing the launcher keeps the game running, but its play time for this session will not be recorded.":
        "Fechar o launcher mantém o jogo aberto, mas o tempo desta sessão não será registrado.",
    "Keep Launcher Open": "Manter aberto",
    "Close Anyway": "Fechar mesmo assim",
    "Native Linux launcher for the MojoRecomp ports. You must provide your own legally obtained Xbox 360 game.":
        "Launcher nativo para Linux dos ports do MojoRecomp. Você deve fornecer sua própria cópia "
        "legal do jogo de Xbox 360.",
    "Missing {name}": "Falta {name}",
    "{path}: unexpected size": "{path}: tamanho inesperado",
    "Verifying {path}": "Verificando {path}",
    "{path}: SHA-256 mismatch": "{path}: SHA-256 não confere",
    "extract-xiso is not built yet. Build the runtime toolchain first.":
        "O extract-xiso ainda não foi compilado. Compile as ferramentas primeiro.",
    "Destination folder is not empty: {path}": "A pasta de destino não está vazia: {path}",
    "Reading ISO": "Lendo a ISO",
    "This ISO does not look like {name}": "Esta ISO não parece ser de {name}",
    "Extracting {name}": "Extraindo {name}",
    "Verifying files": "Verificando arquivos",
    "Verification failed: {problems}": "A verificação falhou: {problems}",
    "Preparing build toolchain": "Preparando as ferramentas de compilação",
    "Recompiling game code and runtime": "Recompilando o código do jogo e o runtime",
    "Building runtime": "Compilando o runtime",
    "Translating PowerPC code ({pct}%)": "Traduzindo código PowerPC ({pct}%)",
    "Runtime ready": "Runtime pronto",
    "The Localization Pack folder is missing: {path}": "A pasta do Localization Pack não foi encontrada: {path}",
    "Never": "Nunca",
    "Less than a minute": "Menos de um minuto",
    "Just now": "Agora mesmo",
    "{n} min ago": "Há {n} min",
    "{n} h ago": "Há {n} h",
    "Yesterday": "Ontem",
    "TitanJack was added to your applications menu": "O TitanJack foi adicionado ao seu menu de aplicativos",
    "Applications menu entry updated": "Atalho do menu de aplicativos atualizado",
    "Desktop": "Área de trabalho",
    "Show in applications menu": "Mostrar no menu de aplicativos",
    "Optimize for this CPU (experimental)": "Otimizar para esta CPU (experimental)",
    "Compiles with every instruction your processor supports (AVX2, FMA...). The gain is usually small and the runtime will not run on other PCs. Rebuild to apply.":
        "Compila com todas as instruções que o seu processador suporta (AVX2, FMA...). O ganho costuma ser pequeno e o runtime não funcionará em outros PCs. Recompile para aplicar.",
    "Rebuild the runtime to apply this change": "Recompile o runtime para aplicar a mudança",
    "Optimized for this CPU": "Otimizado para esta CPU",
    "Generic x86-64 build": "Compilação genérica x86-64",
}
_ES["Game settings"] = "Ajustes del juego"

_TRANSLATIONS = {"es": _ES, "pt_br": _PT}
