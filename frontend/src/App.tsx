import { BrowserRouter, Route, Routes } from "react-router";
import { AuthProvider } from "./context/AuthContext";
import { ToastProvider } from "./context/ToastContext";
import RequireAuth from "./components/RequireAuth";
import RequireStaff from "./components/RequireStaff";
import Layout from "./components/Layout";
import NotFound from "./components/NotFound";
import Account from "./pages/Account";
import Invites from "./pages/Invites";
import Settings from "./pages/Settings";
import ApplicationDetailPage from "./pages/detail/ApplicationDetail";
import ApplicationForm from "./pages/ApplicationForm";
import ApplicationList from "./pages/ApplicationList";
import BoardPage from "./pages/Board";
import ContactDetailPage from "./pages/ContactDetail";
import Contacts from "./pages/Contacts";
import Dashboard from "./pages/Dashboard";
import More from "./pages/More";
import Offers from "./pages/Offers";
import Reminders from "./pages/Reminders";
import SignIn from "./pages/auth/SignIn";
import SignUp from "./pages/auth/SignUp";
import VerifyEmail from "./pages/auth/VerifyEmail";
import ForgotPassword from "./pages/auth/ForgotPassword";
import ResetPassword from "./pages/auth/ResetPassword";

export default function App() {
  return (
    <BrowserRouter>
      <AuthProvider>
        <ToastProvider>
          <Routes>
            <Route path="/sign-in" element={<SignIn />} />
            <Route path="/sign-up" element={<SignUp />} />
            <Route path="/verify-email" element={<VerifyEmail />} />
            <Route path="/verify-email/:key" element={<VerifyEmail />} />
            <Route path="/forgot-password" element={<ForgotPassword />} />
            <Route path="/reset-password/:key" element={<ResetPassword />} />
            <Route element={<RequireAuth />}>
              <Route element={<Layout />}>
                <Route path="/" element={<Dashboard />} />
                <Route path="/board" element={<BoardPage />} />
                <Route path="/applications" element={<ApplicationList />} />
                <Route path="/applications/new" element={<ApplicationForm />} />
                <Route path="/applications/:id" element={<ApplicationDetailPage />} />
                <Route path="/applications/:id/edit" element={<ApplicationForm />} />
                <Route path="/contacts" element={<Contacts />} />
                <Route path="/contacts/:id" element={<ContactDetailPage />} />
                <Route path="/offers" element={<Offers />} />
                <Route path="/reminders" element={<Reminders />} />
                <Route path="/settings" element={<Settings />} />
                <Route path="/account" element={<Account />} />
                <Route element={<RequireStaff />}>
                  <Route path="/invites" element={<Invites />} />
                </Route>
                <Route path="/more" element={<More />} />
                <Route path="*" element={<NotFound />} />
              </Route>
            </Route>
          </Routes>
        </ToastProvider>
      </AuthProvider>
    </BrowserRouter>
  );
}
