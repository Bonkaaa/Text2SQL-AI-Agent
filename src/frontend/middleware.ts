import { NextResponse } from "next/server";
import type { NextRequest } from "next/server";

export function middleware(request: NextRequest) {
  const { pathname } = request.nextUrl;
  const token = request.cookies.get("querypilot_token")?.value;

  const isAuthPage = pathname.startsWith("/login");
  const isPublicAsset =
    pathname.startsWith("/_next") ||
    pathname.startsWith("/api") ||
    pathname.includes(".") ||
    pathname.startsWith("/favicon.ico");

  if (isPublicAsset) {
    return NextResponse.next();
  }

  // 1. Nếu vào root "/"
  if (pathname === "/") {
    if (token) {
      return NextResponse.redirect(new URL("/workspace", request.url));
    }
    return NextResponse.redirect(new URL("/login", request.url));
  }

  // 2. Nếu đã đăng nhập mà lại vào /login -> tự động redirect về /workspace
  if (isAuthPage && token) {
    return NextResponse.redirect(new URL("/workspace", request.url));
  }

  // 3. Nếu chưa đăng nhập mà truy cập các trang nội bộ (workspace, dashboard, settings...)
  if (!token && !isAuthPage) {
    const loginUrl = new URL("/login", request.url);
    loginUrl.searchParams.set("from", pathname);
    return NextResponse.redirect(loginUrl);
  }

  return NextResponse.next();
}

export const config = {
  matcher: [
    /*
     * Match all request paths except for static files & api
     */
    "/((?!api|_next/static|_next/image|favicon.ico).*)",
  ],
};
