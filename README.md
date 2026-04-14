# pasar de audio a texto

aplicacion de escritorio para transcribir audio a texto usando inteligencia artificial (whisper).

## caracteristicas

- grabar audio directamente desde el microfono
- cargar archivos de audio (mp3, wav, ogg, flac, m4a)
- transcripcion automatica con ia (offline)
- exportar audio grabado a diferentes formatos
- copiar el texto transcrito al portapapeles

## requisitos

- python 3.12
- ffmpeg

## instalacion

1. instalar dependencias de python:
```bash
pip install --break-system-packages -r requirements.txt
```

2. instalar ffmpeg:
```bash
sudo apt install ffmpeg
```

## uso

ejecutar el script:
```bash
python3 "pasar de audio a texto.py"
```

la primera vez se descargara el modelo de ia (aprox 74mb), luego funcionara completamente offline.

## notas

- la transcripcion esta configurada en español
- el modelo usado es "base" de whisper (rapido y preciso)
- requiere conexion a internet solo para descargar el modelo la primera vez
