import { cookies } from "next/headers";
import { redirect } from "next/navigation";

export const dynamic = "force-dynamic";
export const revalidate = 0;

export default function RootPage() {
  const cookieStore = cookies();
  const token = cookieStore.get("querypilot_token")?.value;

  if (token) {
    redirect("/workspace");
  } else {
    redirect("/login");
  }
}
