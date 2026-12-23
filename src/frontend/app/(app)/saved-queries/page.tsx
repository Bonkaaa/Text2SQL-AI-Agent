import { redirect } from "next/navigation";

export default function SavedQueriesRedirect(): never {
  redirect("/workspace");
}
