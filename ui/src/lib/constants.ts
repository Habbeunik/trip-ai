import type { AgentProfile, FeatureCard, StarterTrip } from "@/types/chat";

export const AGENT: AgentProfile = {
  name: "TripMind",
  tagline: "Your AI travel concierge",
  welcome:
    "Tell me about a trip and I'll plan it end to end — flights, stays, activities, and a day-by-day itinerary.",
  introHeading: "What's on your mind today?",
  introSubtext: "Plan flights, stays, and day-by-day itineraries — just ask.",
  introPrompt: "Popular trips",
  welcomeBack: "Welcome back",
};

export const FEATURE_CARDS: FeatureCard[] = [
  {
    id: "weekend",
    title: "Weekend escape",
    description: "Quick getaways with flights, hotel, and a loose itinerary.",
    prompt: "Trip from NYC to Lisbon, leaving July 12 for a week",
    icon: "compass",
  },
  {
    id: "budget",
    title: "Budget-friendly",
    description: "Stretch your budget without sacrificing the experience.",
    prompt: "Budget-friendly 10-day trip to Thailand for two",
    icon: "wallet",
  },
  {
    id: "surprise",
    title: "Surprise me",
    description: "Not sure where to go? I'll suggest somewhere great.",
    prompt: "Surprise me — somewhere warm and walkable in October",
    icon: "sparkles",
  },
];

export const STARTER_TRIPS: StarterTrip[] = [
  {
    id: "europe",
    title: "7-day trip to Europe",
    prompt: "Plan a 7-day trip to Europe this summer, starting from NYC",
  },
  {
    id: "thailand",
    title: "Budget trip to Thailand",
    prompt: "Budget-friendly 10-day trip to Thailand for two",
  },
  {
    id: "lisbon",
    title: "Weekend in Lisbon",
    prompt: "Trip from NYC to Lisbon, leaving July 12 for a week",
  },
];

export const SPLASH_STORAGE_KEY = "tripmind-splash-seen";
export const THEME_STORAGE_KEY = "tripmind-theme";

export const CHAT_DISCLAIMER = "TripMind can be inaccurate; please double-check its responses.";
