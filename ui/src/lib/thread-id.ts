import { generateId } from "@/lib/utils";

/** Create a fresh conversation thread id (one per page load). */
export function createThreadId(): string {
  return generateId();
}
