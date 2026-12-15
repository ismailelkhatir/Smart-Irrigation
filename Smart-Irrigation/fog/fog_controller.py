# ==========================================
# SMART IRRIGATION - FOG CONTROLLER
# ==========================================

import json
import paho.mqtt.client as mqtt

# Configuration de la connexion MQTT
BROKER = "localhost"
PORT = 1883

# Les trois zones agricoles
ZONES = ["zone1", "zone2", "zone3"]

# Stocker les dernières données reçues de chaque zone
zone_data = {}

# Stocker l'état actuel des pompes
pump_states = {
    zone: "UNKNOWN" for zone in ZONES
}


# Fonction exécutée après la connexion au broker MQTT
def on_connect(client, userdata, flags, reason_code, properties):

    if reason_code == 0:
        print("Fog Controller connected to MQTT Broker!")

        # Recevoir les données des capteurs de toutes les zones
        client.subscribe("farm/+/sensors")

        # Recevoir l'état des pompes de toutes les zones
        client.subscribe("farm/+/pump/status")

        print("Fog is monitoring all agricultural zones...")

    else:
        print(f"Connection failed: {reason_code}")


# Fonction exécutée à chaque réception d'un message MQTT
def on_message(client, userdata, msg):

    try:

        # Décoder le message MQTT
        payload = msg.payload.decode()

        # Identifier le type de message grâce au topic
        topic_parts = msg.topic.split("/")

        # Extraire le nom de la zone
        zone = topic_parts[1]

        # Vérifier que la zone appartient à notre ferme
        if zone not in ZONES:
            return

        # Traiter les données des capteurs
        if topic_parts[2] == "sensors":

            # Convertir le message JSON en dictionnaire Python
            data = json.loads(payload)

            # Actualiser les dernières données de cette zone
            zone_data[zone] = data

            # Lancer l'analyse globale lorsque les 3 zones sont disponibles
            if len(zone_data) == len(ZONES):
                analyze_farm(client)

        # Traiter l'état de la pompe
        elif topic_parts[2] == "pump":

            # Enregistrer le nouvel état de la pompe
            pump_states[zone] = payload

    except (ValueError, KeyError, IndexError, json.JSONDecodeError) as error:

        # Afficher les erreurs de données sans arrêter le Fog
        print(f"Invalid MQTT message: {error}")


# Fonction d'analyse globale de la ferme
def analyze_farm(client):

    # Calculer la moyenne de l'humidité du sol
    moisture_values = [
        zone_data[zone]["soil_moisture"]
        for zone in ZONES
    ]

    average_moisture = sum(moisture_values) / len(moisture_values)

    # Identifier les zones dont le sol est sec
    dry_zones = [
        zone
        for zone in ZONES
        if zone_data[zone]["soil_moisture"] < 30
    ]

    # Compter les pompes actuellement actives
    active_pumps = sum(
        1 for zone in ZONES
        if pump_states[zone] == "ON"
    )

    # Construire le rapport global du Fog
    report = {
        "average_soil_moisture": round(average_moisture, 2),
        "dry_zones": dry_zones,
        "active_pumps": active_pumps,
        "zones": zone_data
    }

    # Afficher le résumé global dans le terminal
    print("\n========== FOG FARM ANALYSIS ==========")
    print(f"Average soil moisture: {average_moisture:.2f}%")
    print(f"Dry zones: {dry_zones}")
    print(f"Active pumps: {active_pumps}/3")

    # Afficher les données de chaque zone
    for zone in ZONES:
        moisture = zone_data[zone]["soil_moisture"]

        print(
            f"{zone} | "
            f"Moisture: {moisture}% | "
            f"Pump: {pump_states[zone]}"
        )

    print("=======================================\n")

    # Publier le rapport global vers MQTT pour le Cloud et Node-RED
    client.publish(
        "farm/fog/summary",
        json.dumps(report),
        qos=1
    )


# Créer un client MQTT avec un identifiant unique pour Fog
client = mqtt.Client(
    callback_api_version=mqtt.CallbackAPIVersion.VERSION2,
    client_id="smart_farm_fog"
)

# Associer les fonctions de connexion et de réception
client.on_connect = on_connect
client.on_message = on_message


# Démarrer le Fog Controller
print("Starting Fog Controller...")

try:

    # Se connecter au broker MQTT
    client.connect(BROKER, PORT, 60)

    # Garder le programme actif pour recevoir les messages
    client.loop_forever()

except KeyboardInterrupt:

    # Arrêter proprement le programme avec Ctrl+C
    print("\nFog Controller stopped.")
    client.disconnect()