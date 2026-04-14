import tkinter as tk
from tkinter import filedialog, messagebox, scrolledtext
import threading
import queue
import os
import numpy as np

import sounddevice as sd
import soundfile as sf
from pydub import AudioSegment
import whisper

class AplicacionTranscriptor:
    def __init__(self, root):
        self.root = root
        self.root.title("pasar de audio a texto")
        self.root.geometry("450x600")
        self.root.resizable(False, False)
        self.root.configure(padx=20, pady=20)

        self.audio_path = None
        self.is_recording = False
        self.model = None
        self.q = queue.Queue()
        self.recorded_data = []
        self.samplerate = 16000

        self.crear_interfaz()
        
        threading.Thread(target=self.cargar_modelo_ia, daemon=True).start()

    def crear_interfaz(self):
        tk.Label(self.root, text="1. selecciona o graba audio", font=("arial", 12, "bold")).pack(pady=(0, 10))
        
        frame_botones_audio = tk.Frame(self.root)
        frame_botones_audio.pack(fill="x")

        self.btn_cargar = tk.Button(frame_botones_audio, text="📁 subir archivo", width=15, command=self.cargar_archivo)
        self.btn_cargar.pack(side="left", padx=5)

        self.btn_grabar = tk.Button(frame_botones_audio, text="🔴 grabar audio", width=15, command=self.toggle_grabacion, bg="#ffcccc")
        self.btn_grabar.pack(side="right", padx=5)

        self.lbl_estado_audio = tk.Label(self.root, text="ningun audio seleccionado", fg="gray")
        self.lbl_estado_audio.pack(pady=5)

        self.btn_exportar = tk.Button(self.root, text="💾 exportar audio grabado", command=self.exportar_audio, state=tk.DISABLED)
        self.btn_exportar.pack(pady=5)

        tk.Frame(self.root, height=2, bd=1, relief="sunken").pack(fill="x", pady=15)

        tk.Label(self.root, text="2. transcripcion con ia", font=("arial", 12, "bold")).pack(pady=(0, 10))
        
        self.btn_transcribir = tk.Button(self.root, text="⚡ transcribir audio", command=self.iniciar_transcripcion, bg="#ccffcc", font=("arial", 10, "bold"), height=2)
        self.btn_transcribir.pack(fill="x", pady=5)

        self.txt_resultado = scrolledtext.ScrolledText(self.root, wrap=tk.WORD, width=50, height=12, font=("arial", 10))
        self.txt_resultado.pack(pady=10)

        self.btn_copiar = tk.Button(self.root, text="📋 copiar texto", command=self.copiar_texto)
        self.btn_copiar.pack()

    def cargar_modelo_ia(self):
        self.btn_transcribir.config(state=tk.DISABLED, text="cargando ia (espera)...")
        try:
            self.model = whisper.load_model("base")
            self.btn_transcribir.config(state=tk.NORMAL, text="⚡ transcribir audio")
        except Exception as e:
            messagebox.showerror("error ia", f"no se pudo cargar el modelo: {str(e)}")

    def cargar_archivo(self):
        ruta = filedialog.askopenfilename(
            title="seleccionar audio",
            filetypes=[("archivos de audio", "*.mp3 *.wav *.ogg *.flac *.m4a")]
        )
        if ruta:
            self.audio_path = ruta
            self.lbl_estado_audio.config(text=f"archivo cargado: {os.path.basename(ruta)}", fg="green")
            self.btn_exportar.config(state=tk.NORMAL)

    def toggle_grabacion(self):
        if not self.is_recording:
            self.empezar_grabacion()
        else:
            self.detener_grabacion()

    def callback_grabacion(self, indata, frames, time, status):
        if self.is_recording:
            self.q.put(indata.copy())

    def empezar_grabacion(self):
        self.is_recording = True
        self.recorded_data = []
        self.q = queue.Queue()
        
        self.btn_grabar.config(text="⏹️ detener grabacion", bg="#ff9999")
        self.btn_cargar.config(state=tk.DISABLED)
        self.btn_transcribir.config(state=tk.DISABLED)
        self.lbl_estado_audio.config(text="grabando... habla ahora.", fg="red")

        self.stream = sd.InputStream(samplerate=self.samplerate, channels=1, callback=self.callback_grabacion)
        self.stream.start()

        def capturar_datos():
            while self.is_recording or not self.q.empty():
                try:
                    data = self.q.get(timeout=0.1)
                    self.recorded_data.append(data)
                except queue.Empty:
                    pass
        
        threading.Thread(target=capturar_datos, daemon=True).start()

    def detener_grabacion(self):
        self.is_recording = False
        self.stream.stop()
        self.stream.close()

        self.btn_grabar.config(text="🔴 grabar audio", bg="#ffcccc")
        self.btn_cargar.config(state=tk.NORMAL)
        self.btn_transcribir.config(state=tk.NORMAL)

        if self.recorded_data:
            audio_concat = np.concatenate(self.recorded_data, axis=0)
            self.audio_path = "grabacion_temporal.wav"
            sf.write(self.audio_path, audio_concat, self.samplerate)
            
            self.lbl_estado_audio.config(text="audio grabado exitosamente.", fg="green")
            self.btn_exportar.config(state=tk.NORMAL)

    def exportar_audio(self):
        if not self.audio_path or not os.path.exists(self.audio_path):
            messagebox.showwarning("aviso", "no hay audio para exportar.")
            return

        ruta_guardado = filedialog.asksaveasfilename(
            title="exportar audio",
            defaultextension=".mp3",
            filetypes=[("archivo mp3", "*.mp3"), ("archivo wav", "*.wav"), ("archivo ogg", "*.ogg")]
        )

        if ruta_guardado:
            try:
                audio = AudioSegment.from_file(self.audio_path)
                extension = ruta_guardado.split('.')[-1]
                audio.export(ruta_guardado, format=extension)
                messagebox.showinfo("exito", "audio exportado correctamente.")
            except Exception as e:
                messagebox.showerror("error de exportacion", f"hubo un error: {str(e)}")

    def iniciar_transcripcion(self):
        if not self.audio_path or not os.path.exists(self.audio_path):
            messagebox.showwarning("aviso", "primero sube o graba un audio.")
            return

        self.btn_transcribir.config(state=tk.DISABLED, text="analizando con ia...")
        self.txt_resultado.delete(1.0, tk.END)
        self.txt_resultado.insert(tk.END, "transcribiendo... por favor, espera.")

        threading.Thread(target=self.proceso_transcripcion, daemon=True).start()

    def proceso_transcripcion(self):
        try:
            resultado = self.model.transcribe(self.audio_path, fp16=False, language='spanish')
            texto = resultado["text"]
            
            self.root.after(0, self.mostrar_resultado, texto.strip())
        except Exception as e:
            error_msg = f"error al transcribir:\n{str(e)}"
            self.root.after(0, self.mostrar_resultado, error_msg)

    def mostrar_resultado(self, texto):
        self.txt_resultado.delete(1.0, tk.END)
        self.txt_resultado.insert(tk.END, texto)
        self.btn_transcribir.config(state=tk.NORMAL, text="⚡ transcribir audio")

    def copiar_texto(self):
        texto = self.txt_resultado.get(1.0, tk.END).strip()
        if texto:
            self.root.clipboard_clear()
            self.root.clipboard_append(texto)
            messagebox.showinfo("copiado", "¡el texto ha sido copiado al portapapeles!")

if __name__ == "__main__":
    app_root = tk.Tk()
    app = AplicacionTranscriptor(app_root)
    app_root.mainloop()
