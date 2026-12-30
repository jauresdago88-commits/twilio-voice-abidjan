import os
from flask import Flask, request, Response
from twilio.twiml.voice_response import VoiceResponse, Gather

app = Flask(__name__)

@app.route("/", methods=["GET"])
def health():
    return "OK", 200

@app.route("/voice", methods=["GET", "POST"])
def voice():
    response = VoiceResponse()
    gather = Gather(input="speech", action="/handle-speech", method="POST", language="fr-FR", speech_timeout="auto")
    gather.say("Bonjour, je vous écoute. Parlez après le bip.", language="fr-FR")
    response.append(gather)
    response.say("Je n'ai rien entendu. Rappelez si besoin. Au revoir.", language="fr-FR")
    response.hangup()
    return Response(str(response), mimetype="text/xml")

@app.route("/handle-speech", methods=["POST"])
def handle_speech():
    speech_result = (request.form.get("SpeechResult") or "").strip()
    confidence = request.form.get("Confidence", "")
    response = VoiceResponse()
    if speech_result:
        app.logger.info(f"SpeechResult ({confidence}): {speech_result}")
        gather = Gather(input="speech", action="/handle-speech", method="POST", language="fr-FR", speech_timeout="auto")
        gather.say(f"Vous avez dit : {speech_result}. Souhaitez-vous ajouter autre chose ?", language="fr-FR")
        response.append(gather)
    else:
        response.say("Désolé, je n'ai pas bien compris. Pouvez-vous répéter ?", language="fr-FR")
        response.redirect("/voice", method="POST")
    return Response(str(response), mimetype="text/xml")

if __name__ == "__main__":
    port = int(os.environ.get("PORT", 5000))
    app.run(host="0.0.0.0", port=port)
