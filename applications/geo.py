"""Nigeria's 36 states + FCT, grouped into the six geopolitical zones."""

ZONES = {
    "North Central": ["Benue", "Kogi", "Kwara", "Nasarawa", "Niger", "Plateau", "FCT Abuja"],
    "North East": ["Adamawa", "Bauchi", "Borno", "Gombe", "Taraba", "Yobe"],
    "North West": ["Jigawa", "Kaduna", "Kano", "Katsina", "Kebbi", "Sokoto", "Zamfara"],
    "South East": ["Abia", "Anambra", "Ebonyi", "Enugu", "Imo"],
    "South South": ["Akwa Ibom", "Bayelsa", "Cross River", "Delta", "Edo", "Rivers"],
    "South West": ["Ekiti", "Lagos", "Ogun", "Ondo", "Osun", "Oyo"],
}

STATE_TO_ZONE = {state: zone for zone, states in ZONES.items() for state in states}


def zone_for(country, state):
    """Zone for a Nigerian state; empty string for other countries or unknown states."""
    if country != "Nigeria":
        return ""
    return STATE_TO_ZONE.get(state, "")
