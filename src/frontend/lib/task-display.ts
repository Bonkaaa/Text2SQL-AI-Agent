/** Remove the backend's canonical prompt suffix from a user-facing task label. */
export function taskDisplayDescription(description?: string | null): string {
  return (description || "").split(/\s*===\s*CANONICAL BACKEND ANALYSIS SCOPE\b/i)[0].trim();
}
