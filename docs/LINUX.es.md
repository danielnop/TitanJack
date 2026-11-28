# Jugar en Linux con TitanJack

[English](LINUX.md)

TitanJack ejecuta **Crash of the Titans** de forma nativa en Linux usando el runtime
recompilado de MojoRecomp. No es un emulador: el código de Xbox 360 se traduce a C++ y
se compila en tu propio equipo a partir de **tu propia imagen del disco**.

> [!IMPORTANT]
> TitanJack no incluye el juego. Necesitas tu propia copia legal de **Crash of the
> Titans** de Xbox 360 en formato `.iso`.

## Índice

1. [Requisitos](#1-requisitos)
2. [Instalación rápida (recomendada)](#2-instalación-rápida-recomendada)
3. [Instalación manual por distribución](#3-instalación-manual-por-distribución)
4. [Primer uso: instalar el juego](#4-primer-uso-instalar-el-juego)
5. [Cómo se usa TitanJack](#5-cómo-se-usa-titanjack)
6. [Dónde están tus archivos](#6-dónde-están-tus-archivos)
7. [Actualizar y desinstalar](#7-actualizar-y-desinstalar)
8. [Solución de problemas](#8-solución-de-problemas)

## 1. Requisitos

| Elemento | Mínimo |
| --- | --- |
| CPU | x86 de 64 bits (x86_64) con AVX |
| GPU | Driver Vulkan 1.3 (Mesa para AMD/Intel, driver propietario para NVIDIA) |
| Disco | Unos 15 GB libres durante la instalación (ISO + juego extraído + compilación) |
| Escritorio | Cualquiera, Wayland o X11 |
| Librerías | GTK 4, libadwaita 1.6 o superior, SDL3 |

| Distribución | Estado |
| --- | --- |
| Arch Linux, CachyOS, EndeavourOS, Manjaro | Probado (CachyOS) |
| Fedora 41 o superior | Debería funcionar |
| Debian 13 (trixie) o superior | Debería funcionar |
| Ubuntu 25.04 o superior (y derivadas) | Debería funcionar |
| openSUSE Tumbleweed | Debería funcionar |
| Ubuntu 24.04 LTS, Debian 12, Linux Mint 22 | Demasiado antiguas (sin SDL3 / libadwaita vieja) |

"Debería funcionar" significa que existen los paquetes, pero el flujo completo solo se
ha probado en CachyOS. Se agradecen los reportes.

## 2. Instalación rápida (recomendada)

Abre una terminal y ejecuta:

```bash
git clone --recursive https://github.com/danielnop/TitanJack.git
cd TitanJack
./install.sh
```

El instalador:

1. Detecta tu distribución e instala los paquetes necesarios (te pedirá la contraseña).
2. Compila las herramientas de recompilación (unos minutos, solo la primera vez).
3. Añade **TitanJack** a tu menú de aplicaciones.

Lo primero que hace el instalador es preguntarte el idioma (English, Español, Português);
la opción sugerida es el idioma de tu sistema, y lo que elijas se usa también en el
launcher. Para no preguntar: `./install.sh --lang es` (o `en`, `pt_br`).

Para ver qué paquetes instalaría sin instalar nada: `./install.sh --print-deps`.

## 3. Instalación manual por distribución

Instala `git`, clona el repositorio y después los paquetes de tu sistema.

```bash
git clone --recursive https://github.com/danielnop/TitanJack.git
cd TitanJack
```

### Arch Linux / CachyOS / EndeavourOS / Manjaro

```bash
sudo pacman -S --needed git cmake ninja clang lld python rsync patch p7zip sdl3 freetype2 fontconfig vulkan-icd-loader python-gobject gtk4 libadwaita
```

Driver de GPU: `vulkan-radeon` (AMD), `vulkan-intel` (Intel) o `nvidia-utils` (NVIDIA).

### Fedora

```bash
sudo dnf install git cmake ninja-build clang lld python3 rsync patch p7zip p7zip-plugins SDL3-devel freetype-devel fontconfig-devel vulkan-loader mesa-vulkan-drivers python3-gobject gtk4 libadwaita
```

### Debian 13+ / Ubuntu 25.04+ / derivadas

```bash
sudo apt install git cmake ninja-build clang lld python3 rsync patch p7zip-full libsdl3-dev libfreetype-dev libfontconfig-dev libvulkan1 mesa-vulkan-drivers python3-gi gir1.2-gtk-4.0 gir1.2-adw-1
```

### openSUSE Tumbleweed

```bash
sudo zypper install git cmake ninja clang lld python3 rsync patch 7zip SDL3-devel freetype2-devel fontconfig-devel libvulkan1 python3-gobject python3-gobject-Gdk typelib-1_0-Gtk-4_0 typelib-1_0-Adw-1
```

### Extras opcionales (todas las distribuciones)

- `gamemode`: pide al sistema que optimice el rendimiento mientras juegas.
- `mangohud`: muestra FPS y uso del hardware en pantalla.

Ambos aparecen en TitanJack, en **Opciones**, cuando están instalados.

### Terminar la instalación manual

```bash
./install.sh --no-deps
```

## 4. Primer uso: instalar el juego

1. Abre **TitanJack** desde el menú de aplicaciones.
2. Selecciona **Crash of the Titans** y pulsa **INSTALAR**.
3. Elige **Instalar desde ISO** y selecciona tu archivo `.iso`
   (o **Usar carpeta extraída** si ya extrajiste el disco).
4. TitanJack extrae el disco, verifica los archivos importantes con SHA-256 y compila el
   runtime nativo. La primera compilación tarda entre 10 y 20 minutos según tu CPU;
   puedes seguirla en **Detalles**.
5. Pulsa **JUGAR**. La primera vez elegirás el idioma del juego.

La ISO solo se lee, nunca se modifica. Una vez instalado puedes borrarla o guardarla.

### Sacar la ISO de un archivo `.7z`

```bash
7z x "Crash of the Titans.7z"
```

## 5. Cómo se usa TitanJack

| Pestaña | Para qué sirve |
| --- | --- |
| **Resumen** | Jugar, tiempo jugado, última sesión, verificar archivos, abrir carpetas, ver el log |
| **Ajustes** | Modo de pantalla, relación de aspecto, resolución interna, VSync, suavizado, filtrado de texturas, FPS |
| **Idiomas** | Idioma del launcher (English, Español, Português) e idioma del juego (inglés, alemán, francés, español, italiano, neerlandés; portugués de Brasil con el MojoRecomp Localization Pack) |
| **Opciones** | GameMode, MangoHud, argumentos extra, variables de entorno, recompilar el runtime, compilación opcional "Optimizar para esta CPU" (experimental) |

Controles: funcionan mandos de Xbox, PlayStation y genéricos sin configurar nada. Los
controles de teclado están en el [README](../README.md#controls).

## 6. Dónde están tus archivos

| Datos | Ubicación |
| --- | --- |
| Juego instalado | `~/Games/MojoRecomp-Games/cot` (se cambia en **Carpeta de la biblioteca**) |
| Partidas guardadas | `~/.local/share/MojoRecomp/saves/cot` |
| Ajustes del juego | `~/.config/MojoRecomp/cot/settings.toml` |
| Logs | `~/.local/state/MojoRecomp/cot/logs` |
| Ajustes del launcher | `~/.config/TitanJack/launcher.json` |

## 7. Actualizar y desinstalar

Actualizar:

```bash
cd TitanJack
git pull --recurse-submodules
```

Después abre TitanJack, ve a **Opciones** y pulsa **Recompilar**.

Desinstalar con el desinstalador incluido:

```bash
./uninstall.sh
```

Te pregunta el idioma, te deja elegir qué borrar y muestra un resumen antes de borrar
nada:

| Elemento | Se borra por defecto |
| --- | --- |
| Entrada del menú de aplicaciones e icono | Sí |
| Ajustes del launcher (idioma, biblioteca, tiempo jugado) | Sí |
| Ajustes gráficos del juego, caché y logs | Sí (pregunta) |
| Archivos del juego instalado | No (pregunta) |
| Partidas guardadas | No (pregunta, no se puede deshacer) |
| La propia carpeta de TitanJack | No (pregunta) |

Tu ISO nunca se toca, y los paquetes del sistema no se quitan porque otras aplicaciones
pueden usarlos.

Opciones sin preguntas: `./uninstall.sh --yes` (solo lo predeterminado),
`./uninstall.sh --all` (también el juego y la carpeta de TitanJack; las partidas solo con
`--remove-saves`).

Para quitar solo la entrada del menú: `launcher-linux/uninstall-desktop-entry.sh`.

## 8. Solución de problemas

**TitanJack no abre / dice que falta GTK 4 o libadwaita.**
Instala los paquetes del launcher de tu distribución (sección 3). libadwaita debe ser
1.6 o superior.

**La compilación del runtime falla porque no encuentra `SDL3`.**
Tu distribución es demasiado antigua para traer SDL3. Usa una de las de la sección 1.

**La ventana del juego sale negra o se cierra al momento.**
Comprueba que Vulkan funciona: `vulkaninfo --summary` (paquete `vulkan-tools`). Luego
abre **Resumen > Ver último log** y busca líneas con `Vulkan` o `error`.

**No hay sonido.**
TitanJack usa SDL3, que funciona con PipeWire y PulseAudio. Revisa que la salida de audio
no esté silenciada y busca `XAudio host output` en el log.

**"Esta ISO no parece ser de Crash of the Titans" / falla la verificación.**
La imagen está dañada o es otro juego u otra versión regional. La imagen compatible es la
edición USA/Europe (`default.xex` SHA-256
`e76824b242c6c628738c373bdf052d456945d8e343eb934100617fd423e86373`).

**Moví la carpeta de TitanJack y el acceso del menú dejó de funcionar.**
Ejecuta `launcher-linux/titanjack.sh` una vez desde la nueva ubicación; la entrada se
corrige sola.
