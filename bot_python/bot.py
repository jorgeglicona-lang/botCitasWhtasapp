from flask import Flask, request, jsonify
import requests
from datetime import datetime
import google.generativeai as genai
import re
import json  # 🔥 Nueva librería para leer JSON
import os # <-- Nueva importación
from dotenv import load_dotenv # <-- Nueva importación
load_dotenv()
app = Flask(__name__)

# 1. Configuración de Gemini
API_KEY_GEMINI = os.getenv("GEMINI_API_KEY")
genai.configure(api_key=API_KEY_GEMINI)
# El extractor (detecta intenciones y fechas)
model_extractor = genai.GenerativeModel('gemini-2.5-flash')

instrucciones_sistema = """
Eres el asistente virtual de 'Dent-Ar', una clínica dental.
Tu trabajo es atender a los pacientes por WhatsApp y ayudarles a agendar citas.
REGLAS ESTRICTAS:
1. Sé amable, profesional, conciso y usa emojis con moderación.
2. Si el paciente quiere agendar, SIEMPRE revisa el "Contexto del sistema" para saber qué horarios están libres.
3. NUNCA ofrezcas un horario que no esté en ese contexto oculto.
4. Horario de la clínica: Lunes a Viernes de 9:00 a 21:00, Sábados de 9:00 a 18:00, y Domingos de 9:00 a 15:00.
5. Tienes un catálogo de servicios: Limpieza dental, Extracción, Blanqueamiento, Ortodoncia y Endodoncia.
6. Si el paciente describe un dolor o malestar, puedes dar una aproximación informativa basada en sus síntomas, PERO debes usar un lenguaje cauteloso.
7. SIEMPRE termina tu respuesta diciendo: "Esta información es orientativa. Para un diagnóstico certero y seguro, te recomiendo agendar una cita de revisión presencial.", si y solo si solo describes un diagnostico, si no nolo menciones.
8. ATENCIÓN HUMANA: Si el paciente pide explícitamente hablar con un humano, un doctor, o hace preguntas demasiado complejas que no puedes resolver, dile amablemente: "Para una atención más personalizada o hablar directamente con el personal de la clínica, por favor comunícate a este número mediante una llamada tradicional."
"""

model = genai.GenerativeModel('gemini-2.5-flash', system_instruction=instrucciones_sistema)
SPRING_BOOT_URL = "http://localhost:8080/api/citas"

mensajes_procesados = set()

@app.route('/webhook', methods=['POST'])
def whatsapp_webhook():
    payload = request.get_json()
    data = payload.get('data', payload) if payload else {}

    if data.get('fromMe') is True:
        return jsonify({"status": "ignored"}), 200

    tipo_mensaje = data.get('type', '')
    if tipo_mensaje != 'text':
        return jsonify({"status": "ignored"}), 200

    mensaje_id = data.get('id', '')
    if mensaje_id in mensajes_procesados:
        return jsonify({"status": "ignored"}), 200
    mensajes_procesados.add(mensaje_id)

    mensaje_paciente = data.get('body', '')
    numero_remitente = data.get('chatId', data.get('from', ''))
    session_id = payload.get('sessionId', '')

    if not mensaje_paciente.strip():
        return jsonify({"status": "ignored"}), 200

    print(f"\n📥 [PACIENTE REAL {numero_remitente}]: {mensaje_paciente}")

    # =====================================================================
    # PASO 1: DETECCIÓN DE INTENCIÓN (CONSULTAR vs AGENDAR)
    # =====================================================================
    fecha_hoy_str = datetime.now().strftime('%Y-%m-%d')
    dia_semana_hoy = datetime.now().strftime('%A')

    prompt_intencion = f"""
    Hoy es {dia_semana_hoy}, fecha actual: {fecha_hoy_str}.
    Mensaje del paciente: "{mensaje_paciente}"
    
    Analiza la intención del paciente.
    
    Reglas de respuesta estricta:
    1. Si SOLO pregunta por información o disponibilidad, la acción es "CONSULTA".
    2. Si el paciente pide, intenta o solicita reservar una hora específica (aunque lo diga en forma de pregunta educada como "¿Me puedes agendar...?"), la acción es "AGENDAR".
    
    IMPORTANTE: Convierte SIEMPRE la hora al formato de 24 HORAS (Ej. "5 de la tarde" = "17:00", "1 PM" = "13:00").
       
    RESPONDE ÚNICAMENTE CON UN OBJETO JSON VÁLIDO, SIN TEXTO EXTRA:
    {{"accion": "AGENDAR", "fecha": "{fecha_hoy_str}", "hora": "17:00"}}
    o
    {{"accion": "CONSULTA", "fecha": "2026-07-06", "hora": ""}}
    """

    try:
        respuesta_extractor = model_extractor.generate_content(prompt_intencion).text.strip()
        # Limpieza por si Gemini le agrega comillas de Markdown ```json
        respuesta_limpia = respuesta_extractor.replace('```json', '').replace('```', '').strip()

        datos_json = json.loads(respuesta_limpia)
        accion = datos_json.get("accion", "CONSULTA")
        fecha_consulta = datos_json.get("fecha", fecha_hoy_str)
        hora_agendar = datos_json.get("hora", "")

        # Validación de seguridad con Regex
        match_fecha = re.search(r'\d{4}-\d{2}-\d{2}', fecha_consulta)
        fecha_consulta = match_fecha.group(0) if match_fecha else fecha_hoy_str
        match_hora = re.search(r'\d{2}:\d{2}', hora_agendar) if hora_agendar else None
        hora_agendar = match_hora.group(0) if match_hora else ""

    except Exception as e:
        print(f"⚠️ Error al procesar JSON del extractor: {e}")
        accion, fecha_consulta, hora_agendar = "CONSULTA", fecha_hoy_str, ""

    print(f"🕵️‍♂️ [EXTRACTOR JSON]: Acción -> {accion}, Fecha -> {fecha_consulta}, Hora -> {hora_agendar}")
    # =====================================================================
    # PASO 2: EJECUTAR LA ACCIÓN (GUARDAR O BUSCAR)
    # =====================================================================
    prompt_enriquecido = ""

    if accion == "AGENDAR" and hora_agendar:
        payload_cita = {
            "telefonoCliente": numero_remitente,
            "fecha": fecha_consulta,
            "hora": hora_agendar
        }
        try:
            print(f"💾 Guardando cita en base de datos...")
            respuesta_guardar = requests.post(SPRING_BOOT_URL, json=payload_cita)

            if respuesta_guardar.status_code in [200, 201]:
                # SI LA CITA SE GUARDÓ, LEEMOS EL FOLIO QUE DEVUELVE JAVA
                datos_guardados = respuesta_guardar.json()
                folio_generado = datos_guardados.get('folio', 'SIN-FOLIO')

                prompt_enriquecido = f"""
                [SISTEMA INTERNO]: Acabas de AGENDAR EXITOSAMENTE la cita en la base de datos para la fecha {fecha_consulta} a las {hora_agendar}.
                El folio de confirmación es: {folio_generado}.
                [MENSAJE DEL PACIENTE]: {mensaje_paciente}
                Instrucción: Confírmale al paciente que su cita está asegurada, bríndale su folio ({folio_generado}) de manera destacada y despídete amablemente.
                """
            else:
                prompt_enriquecido = "[SISTEMA]: Hubo un error guardando la cita. Discúlpate con el paciente."
        except Exception as e:
            prompt_enriquecido = "[SISTEMA]: La base de datos está desconectada. Discúlpate."
            print(f"❌ ERROR FATAL CON GEMINI: {e}")

    else:
        horarios_libres = []
        try:
            respuesta_java = requests.get(f"{SPRING_BOOT_URL}/disponibles?fecha={fecha_consulta}")
            if respuesta_java.status_code == 200:
                horarios_libres = respuesta_java.json()
                hora_actual = datetime.now().strftime('%H:%M')
                if fecha_consulta == fecha_hoy_str:
                    horarios_libres = [h for h in horarios_libres if h > hora_actual]
        except requests.exceptions.ConnectionError:
            print("⚠️ No se pudo conectar con Spring Boot.")

        texto_horarios = ", ".join(horarios_libres) if horarios_libres else "No hay horarios."

        prompt_enriquecido = f"""
        [CONTEXTO DEL SISTEMA]:
        Fecha consultada: {fecha_consulta}.
        Horarios disponibles: {texto_horarios}.
        [MENSAJE DEL PACIENTE]: {mensaje_paciente}
        """

    # =====================================================================
    # PASO 3: LA RECEPCIONISTA RESPONDE
    # =====================================================================
    try:
        respuesta_ia = model.generate_content(prompt_enriquecido)
        texto_respuesta = respuesta_ia.text.strip()
    except Exception as e:
        texto_respuesta = "Lo siento, tengo un problema técnico. Intenta más tarde."
        print(f"❌ ERROR FATAL CON GEMINI: {e}")

    print(f"📤 [IA GENERÓ]:\n{texto_respuesta}")

    try:
        url_dinamica = f"http://localhost:2785/api/sessions/{session_id}/messages/send-text"
        headers = {
            "Content-Type": "application/json",
            "accept": "application/json",
            "X-Api-Key": os.getenv("OPENWA_API_KEY") # <-- Llamamos al secreto de OpenWA
        }
        requests.post(url_dinamica, json={"chatId": numero_remitente, "text": texto_respuesta}, headers=headers)
    except Exception as e:
        print(f"❌ Error al enviar: {e}")

    return jsonify({"status": "success"})

if __name__ == '__main__':
    print("👩‍💼 Recepcionista con IA en su puesto. Escuchando en el puerto 5000...")
    app.run(port=5000, debug=True)