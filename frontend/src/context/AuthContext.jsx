import { createContext, useCallback, useContext, useEffect, useState } from "react";
import {
  createUserWithEmailAndPassword,
  onAuthStateChanged,
  signInWithEmailAndPassword,
  signInWithPopup,
  signOut,
  updateProfile,
} from "firebase/auth";
import { auth, googleProvider, isFirebaseConfigured } from "../services/firebase";
import { fetchMyProfile, updateMyProfile } from "../services/userApi";

const AuthContext = createContext(null);

function formatFirebaseError(err) {
  const code = err?.code || "";
  switch (code) {
    case "auth/invalid-credential":
    case "auth/wrong-password":
    case "auth/user-not-found":
      return "Invalid email or password.";
    case "auth/email-already-in-use":
      return "An account with this email already exists.";
    case "auth/weak-password":
      return "Password must be at least 6 characters.";
    case "auth/popup-closed-by-user":
      return "Google sign-in popup was closed before completing.";
    case "auth/operation-not-allowed":
      return "This sign-in provider is not enabled in Firebase Authentication Console.";
    default:
      return err?.message || "Authentication failed.";
  }
}

export function AuthProvider({ children }) {
  const [user, setUser] = useState(null);
  const [profile, setProfile] = useState(null);
  const [loading, setLoading] = useState(isFirebaseConfigured);
  const [profileLoading, setProfileLoading] = useState(false);
  const [authError, setAuthError] = useState(null);

  const syncProfile = useCallback(async (firebaseUser) => {
    if (!firebaseUser) {
      setProfile(null);
      return null;
    }
    setProfileLoading(true);
    try {
      const token = await firebaseUser.getIdToken();
      const loaded = await fetchMyProfile(token);
      setProfile(loaded);
      return loaded;
    } catch (err) {
      setAuthError(err.message || "Failed to load user profile from backend.");
      return null;
    } finally {
      setProfileLoading(false);
    }
  }, []);

  useEffect(() => {
    if (!isFirebaseConfigured || !auth) {
      setLoading(false);
      return undefined;
    }

    const unsubscribe = onAuthStateChanged(auth, async (firebaseUser) => {
      setUser(firebaseUser);
      if (firebaseUser) {
        await syncProfile(firebaseUser);
      } else {
        setProfile(null);
      }
      setLoading(false);
    });

    return () => unsubscribe();
  }, [syncProfile]);

  const signUpWithEmail = async (email, password, displayName) => {
    if (!auth) throw new Error("Firebase is not configured.");
    setAuthError(null);
    try {
      const cred = await createUserWithEmailAndPassword(auth, email, password);
      if (displayName?.trim()) {
        await updateProfile(cred.user, { displayName: displayName.trim() });
      }
      const token = await cred.user.getIdToken(true);
      const created = await fetchMyProfile(token);
      setProfile(created);
      return cred.user;
    } catch (err) {
      const msg = formatFirebaseError(err);
      setAuthError(msg);
      throw new Error(msg);
    }
  };

  const signInWithEmail = async (email, password) => {
    if (!auth) throw new Error("Firebase is not configured.");
    setAuthError(null);
    try {
      const cred = await signInWithEmailAndPassword(auth, email, password);
      await syncProfile(cred.user);
      return cred.user;
    } catch (err) {
      const msg = formatFirebaseError(err);
      setAuthError(msg);
      throw new Error(msg);
    }
  };

  const signInWithGoogle = async () => {
    if (!auth || !googleProvider) throw new Error("Firebase is not configured.");
    setAuthError(null);
    try {
      const cred = await signInWithPopup(auth, googleProvider);
      await syncProfile(cred.user);
      return cred.user;
    } catch (err) {
      const msg = formatFirebaseError(err);
      setAuthError(msg);
      throw new Error(msg);
    }
  };

  const logout = async () => {
    if (!auth) return;
    setAuthError(null);
    await signOut(auth);
    setUser(null);
    setProfile(null);
  };

  const saveProfile = async (payload) => {
    if (!user) throw new Error("You must be signed in to update your profile.");
    const token = await user.getIdToken();
    const updated = await updateMyProfile(payload, token);
    setProfile(updated);
    return updated;
  };

  return (
    <AuthContext.Provider
      value={{
        user,
        profile,
        loading,
        profileLoading,
        authError,
        setAuthError,
        isFirebaseConfigured,
        signUpWithEmail,
        signInWithEmail,
        signInWithGoogle,
        logout,
        refreshProfile: () => syncProfile(user),
        saveProfile,
      }}
    >
      {children}
    </AuthContext.Provider>
  );
}

export function useAuth() {
  const ctx = useContext(AuthContext);
  if (!ctx) throw new Error("useAuth must be used inside AuthProvider");
  return ctx;
}
