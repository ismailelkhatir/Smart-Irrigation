
# ==========================================
# SMART IRRIGATION - EDGE CONTROLLER
# ==========================================

import json
import paho.mqtt.client as mqtt

# ------------------------------------------
# 1. MQTT CONFIGURATION
# ------------------------------------------

# Adresse du Broker MQTT (Mosquitto)
BROKER = "localhost"

# Port de communication MQTT
PORT = 1883

# Les zones agricoles de notre ferme
ZONES = ["zone1", "zone2", "zone3"]


# ------------------------------------------
# 2. IRRIGATION THRESHOLDS
# ------------------------------------------

# Si la moisture est inferieure a 30% :
# La pompe doit etre activee.
MOISTURE_ON = 30

# Si la moisture atteint 45% :
# La pompe doit etre arretee.
MOISTURE_OFF = 45


# ------------------------------------------
# 3. INITIAL PUMP STATES
# ------------------------------------------

# None signifie que l'etat initial est encore inconnu.
# Chaque zone possede son propre etat de pompe.

pump_states = {
    zone: None for zone in ZONES
}


# ------------------------------------------
# 4. MQTT CONNECTION CALLBACK
# ------------------------------------------

def on_connect(client, userdata, flags, reason_code, properties):

    # Verification de la connexion au Broker
    if reason_code == 0:

        print("Connected to MQTT Broker!")

        # Abonnement aux donnees des trois zones.
        # Le symbole + represente une seule zone.
        client.subscribe("farm/+/sensors")

        print("Waiting for sensor data...")

    else:
        print(f"Connection failed: {reason_code}")


# ------------------------------------------
# 5. SENSOR MESSAGE CALLBACK
# ------------------------------------------

def on_message(client, userdata, msg):

    try:

        # Conversion du message JSON en dictionnaire Python
        data = json.loads(msg.payload.decode())

        # Extraction du nom de la zone
        zone = data["zone"]

        # Extraction de la valeur de l'humidite du sol
        moisture = float(data["soil_moisture"])

        # Verification de la zone recue
        if zone not in ZONES:
            return

        # Recuperation de l'etat precedent de la pompe
        previous_state = pump_states[zone]


        # --------------------------------------
        # 6. EDGE DECISION LOGIC
        # --------------------------------------

        # Cas 1 : Sol trop sec
        if moisture < MOISTURE_ON:

            # Activer la pompe
            new_state = True

        # Cas 2 : Sol suffisamment humide
        elif moisture >= MOISTURE_OFF:

            # Arreter la pompe
            new_state = False

        else:

            # Entre 30% et 45%, conserver l'etat precedent
            new_state = previous_state

            # Au demarrage, si l'etat est inconnu,
            # on garde la pompe arretee par securite.
            if new_state is None:
                new_state = False


        # Enregistrement du nouvel etat de la pompe
        pump_states[zone] = new_state

        # Conversion de True/False en ON/OFF
        pump_status = "ON" if new_state else "OFF"


        # --------------------------------------
        # 7. DISPLAY EDGE DECISION
        # --------------------------------------

        # Afficher la decision prise localement par Edge
        print(
            f"[EDGE] {zone} | "
            f"Moisture: {moisture}% | "
            f"Pump: {pump_status}"
        )


        # --------------------------------------
        # 8. PUBLISH PUMP STATUS
        # --------------------------------------

        # Publier uniquement si l'etat de la pompe change
        if new_state != previous_state:

            # Topic MQTT destine au statut de la pompe
            topic = f"farm/{zone}/pump/status"

            # Envoyer le statut vers le Broker MQTT
            client.publish(
                topic,
                pump_status,
                qos=1,
                retain=True
            )

            print(f"[MQTT] Published {pump_status} to {topic}")


    except (ValueError, KeyError, json.JSONDecodeError) as error:

        # Gestion des erreurs de donnees recues
        print(f"Invalid sensor message: {error}")


# ------------------------------------------
# 9. MQTT CLIENT CONFIGURATION
# ------------------------------------------

# Creation du client MQTT pour Edge Computing
client = mqtt.Client(
    callback_api_version=mqtt.CallbackAPIVersion.VERSION2,
    client_id="smart_farm_edge"
)

# Association des fonctions aux evenements MQTT
client.on_connect = on_connect
client.on_message = on_message


# ------------------------------------------
# 10. START EDGE CONTROLLER
# ------------------------------------------

print("Starting Edge Controller...")

try:

    # Connexion au Broker MQTT
    client.connect(BROKER, PORT, 60)

    # Maintenir la connexion et ecouter les messages
    client.loop_forever()

except KeyboardInterrupt:

    # Arret propre avec Ctrl + C
    print("\nEdge Controller stopped.")

    # Fermeture de la connexion MQTT
    client.disconnect()
