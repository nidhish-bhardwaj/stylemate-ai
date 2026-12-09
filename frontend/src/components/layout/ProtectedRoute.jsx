import { Navigate, useLocation } from "react-router-dom";
import { useAuth } from "../../context/AuthContext";

export default function ProtectedRoute({ children }) {
  const { user, loading } = useAuth();
  const location = useLocation();

  if (loading) {
    return (
      <div className="flex items-center justify-center min-h-[50vh]">
        <div className="flex items-center gap-3 text-sm text-stone-600 dark:text-zinc-300">
          <span className="h-5 w-5 rounded-full border-2 border-stone-300 border-t-stone-900 dark:border-zinc-700 dark:border-t-amber-400 animate-spin" />
          Checking authentication...
        </div>
      </div>
    );
  }

  if (!user) {
    return <Navigate to="/auth" state={{ from: location }} replace />;
  }

  return children;
}
