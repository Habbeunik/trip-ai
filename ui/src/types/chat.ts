export type MessageRole = "user" | "assistant";

export type ThemeMode = "light" | "dark";

export interface ChatMessage {
  id: string;
  role: MessageRole;
  content: string;
  createdAt: number;
  isStreaming?: boolean;
}

export interface StarterTrip {
  id: string;
  title: string;
  prompt: string;
}

export interface FeatureCard {
  id: string;
  title: string;
  description: string;
  prompt: string;
  icon: "compass" | "wallet" | "sparkles";
}

export interface AgentProfile {
  name: string;
  tagline: string;
  welcome: string;
  introHeading: string;
  introSubtext: string;
  introPrompt: string;
  welcomeBack: string;
}
