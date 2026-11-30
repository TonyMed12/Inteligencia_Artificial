# ¿Cómo aplicar integración continua con GitHub Actions a una app web, de escritorio y móvil?

**Alumno:** José Antonio Medina Ayala  
**Número de control:** 22121289

## ¿Cómo funciona?

Con integración continua, cada vez que subimos código a GitHub, una computadora de GitHub **descarga el proyecto, lo compila para cada plataforma y guarda el resultado**. De esta forma no es necesario compilar manualmente y los errores se detectan desde el momento en que se suben los cambios.

```
subir código → GitHub compila el proyecto → archivos listos (web, apk, exe…)
```

## Cada plataforma se compila en su sistema operativo

| Plataforma | Sistema donde se compila | Resultado |
|---|---|---|
| Web | Linux (`ubuntu-latest`) | carpeta `build/web` |
| Android | Linux (`ubuntu-latest`) | `.apk` |
| Linux | Linux (`ubuntu-latest`) | carpeta con el ejecutable |
| Windows | Windows (`windows-latest`) | `.exe` |
| macOS | Mac (`macos-latest`) | `.app` |
| iOS | Mac (`macos-latest`) | `.ipa` (requiere cuenta de Apple para firmarla) |

## Qué debe tener el YAML

1. Guardarse en la carpeta `.github/workflows/` del repositorio.
2. Decir **cuándo** se ejecuta (por ejemplo, al subir cambios a `main`).
3. Un **trabajo (job) por plataforma**, cada uno en su sistema operativo.
4. En cada trabajo, estos pasos:
   1. Traer el código
   2. Instalar Flutter
   3. Compilar para esa plataforma
   4. Guardar el resultado para descargarlo

## Ejemplo básico (Android)

```yaml
name: Compilar app

on:
  push:
    branches: [main]

jobs:
  android:
    runs-on: ubuntu-latest
    steps:
      - uses: actions/checkout@v4
      - uses: subosito/flutter-action@v2
      - run: flutter build apk --release
      - uses: actions/upload-artifact@v4
        with:
          name: android
          path: build/app/outputs/flutter-apk/app-release.apk
```

## Qué significa cada parte

| Parte del YAML | Qué significa |
|---|---|
| `name` | Nombre del flujo de trabajo. Es el que aparece en la pestaña Actions de GitHub. |
| `on` | Indica cuándo se ejecuta el flujo. En el ejemplo, cada vez que se suben cambios a la rama `main`. |
| `jobs` | Lista de trabajos que GitHub va a realizar. |
| `android` | Nombre del trabajo; identifica qué se está construyendo. |
| `runs-on` | Sistema operativo de la computadora donde se realiza el trabajo (Linux, Windows o macOS). GitHub proporciona una computadora nueva en cada ejecución. |
| `steps` | Pasos del trabajo, que se ejecutan en orden. |
| `uses` | Indica que el paso utiliza una acción ya existente, programada previamente por GitHub o por terceros. |
| `actions/checkout` | Acción que descarga el código del repositorio en la computadora donde se ejecuta el trabajo, ya que esta inicia vacía. |
| `subosito/flutter-action` | Acción que instala Flutter en esa computadora. |
| `run` | Ejecuta un comando, de la misma forma que en una terminal. |
| `flutter build apk --release` | Comando que compila la aplicación para Android. |
| `actions/upload-artifact` | Acción que guarda el archivo generado para que pueda descargarse desde GitHub. |
| `with` | Datos o parámetros que necesita la acción. |
| `path` | Ubicación del archivo que se va a guardar. |

## Para las demás plataformas

Se copia el mismo trabajo y solo se cambian dos cosas: **la computadora** (`runs-on`) y **el comando de compilación** (`run`).

| Plataforma | `runs-on` | `run` |
|---|---|---|
| Web | `ubuntu-latest` | `flutter build web --release` |
| Android | `ubuntu-latest` | `flutter build apk --release` |
| Linux | `ubuntu-latest` | `flutter build linux --release` |
| Windows | `windows-latest` | `flutter build windows --release` |
| macOS | `macos-latest` | `flutter build macos --release` |
| iOS | `macos-latest` | `flutter build ios --release --no-codesign` |

Todos los trabajos corren **al mismo tiempo**, cada uno en su propia computadora.

## Dónde quedan los resultados

- **Pestaña Actions:** al terminar, cada ejecución muestra los archivos generados (web, apk, exe…) para descargarlos. Se borran después de un tiempo.
- **Releases (opcional):** para dejar una versión fija con nombre (por ejemplo `v1.0.0`) y sus archivos en la página del repositorio, sin que se borren.

## Recomendaciones

- No subir al repositorio archivos compilados, contraseñas ni llaves. Las llaves van en **Settings → Secrets** del repositorio.
- Usar la misma versión de Flutter en tu computadora y en GitHub.
- Windows y macOS gastan más minutos gratuitos; Linux es lo más barato.
- Si algo falla, en la pestaña **Actions** se ve en rojo qué paso falló y por qué.
