from typing import Dict

STATUS_LABELS: Dict[str, Dict[str, str]] = {
    "en": {
        "request_created": "Request Created",
        "searching_for_mechanic": "Searching for Mechanic",
        "mechanic_assigned": "Mechanic Assigned",
        "accepted": "Accepted",
        "on_the_way": "On the Way",
        "arrived": "Arrived",
        "service_in_progress": "Service in Progress",
        "completed": "Completed",
        "cancelled": "Cancelled",
    },
    "te": {
        "request_created": "అభ్యర్థన సృష్టించబడింది",
        "searching_for_mechanic": "మెకానిక్ కోసం శోధిస్తోంది",
        "mechanic_assigned": "మెకానిక్ కేటాయించబడ్డారు",
        "accepted": "ఆమోదించబడింది",
        "on_the_way": "మార్గంలో ఉన్నారు",
        "arrived": "చేరుకున్నారు",
        "service_in_progress": "సేవ జరుగుతోంది",
        "completed": "పూర్తయింది",
        "cancelled": "రద్దు చేయబడింది",
    },
    "ta": {
        "request_created": "கோரிக்கை உருவாக்கப்பட்டது",
        "searching_for_mechanic": "மெக்கானிக் தேடப்படுகிறது",
        "mechanic_assigned": "மெக்கானிக் நியமிக்கப்பட்டார்",
        "accepted": "ஏற்றுக்கொள்ளப்பட்டது",
        "on_the_way": "வழியில் உள்ளார்",
        "arrived": "வந்தடைந்தார்",
        "service_in_progress": "சேவை நடைபெறுகிறது",
        "completed": "நிறைவடைந்தது",
        "cancelled": "ரத்து செய்யப்பட்டது",
    },
}

SERVICE_LABELS: Dict[str, Dict[str, str]] = {
    "en": {
        "engine_problem": "Engine Problem",
        "battery_problem": "Battery Problem",
        "tyre_puncture": "Tyre Puncture",
        "fuel_problem": "Fuel Problem",
        "starting_problem": "Starting Problem",
        "electrical_problem": "Electrical Problem",
        "general_repair": "General Repair",
        "towing": "Towing",
        "emergency_fuel_delivery": "Emergency Fuel Delivery",
    },
    "te": {
        "engine_problem": "ఇంజిన్ సమస్య",
        "battery_problem": "బ్యాటరీ సమస్య",
        "tyre_puncture": "టైర్ పంక్చర్",
        "fuel_problem": "ఇంధన సమస్య",
        "starting_problem": "స్టార్టింగ్ సమస్య",
        "electrical_problem": "ఎలక్ట్రికల్ సమస్య",
        "general_repair": "సాధారణ మరమ్మత్తు",
        "towing": "టోయింగ్",
        "emergency_fuel_delivery": "అత్యవసర ఇంధన సరఫరా",
    },
    "ta": {
        "engine_problem": "இயந்திர பிரச்சனை",
        "battery_problem": "பேட்டரி பிரச்சனை",
        "tyre_puncture": "டயர் பஞ்சர்",
        "fuel_problem": "எரிபொருள் பிரச்சனை",
        "starting_problem": "ஸ்டார்டிங் பிரச்சனை",
        "electrical_problem": "மின்சார பிரச்சனை",
        "general_repair": "பொது பழுதுபார்ப்பு",
        "towing": "டோயிங்",
        "emergency_fuel_delivery": "அவசர எரிபொருள் விநியோகம்",
    },
}


def get_status_label(status: str, lang: str = "en") -> str:
    table = STATUS_LABELS.get(lang, STATUS_LABELS["en"])
    return table.get(status, STATUS_LABELS["en"].get(status, status))


def get_service_label(service: str, lang: str = "en") -> str:
    table = SERVICE_LABELS.get(lang, SERVICE_LABELS["en"])
    return table.get(service, SERVICE_LABELS["en"].get(service, service))
