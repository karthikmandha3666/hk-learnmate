import React from 'react';
import { BrowserRouter, Navigate, Route, Routes } from 'react-router-dom';
import { AppShell } from './components/layout/AppShell';
import { AppStateProvider, useAppState } from './context/AppStateContext';
import { AdvisorPage } from './pages/AdvisorPage';
import { ClassroomPage } from './pages/ClassroomPage';
import { CourseDetailsPage } from './pages/CourseDetailsPage';
import { CourseLibraryPage } from './pages/CourseLibraryPage';
import { DashboardPage } from './pages/DashboardPage';
import { LoginPage } from './pages/LoginPage';
import { MyLearningPage } from './pages/MyLearningPage';
import { NotesPage } from './pages/NotesPage';
import { PlanReviewPage } from './pages/PlanReviewPage';
import { ProfileSettingsPage } from './pages/ProfileSettingsPage';
import { ProgressPage } from './pages/ProgressPage';
import { RegisterPage } from './pages/RegisterPage';

const ProtectedRoute: React.FC<{ children: React.ReactNode }> = ({ children }) => {
  const { user } = useAppState();
  if (!user) {
    return <Navigate to="/login" replace />;
  }
  return <>{children}</>;
};

export const AppRoutes: React.FC = () => (
  <Routes>
    <Route path="/login" element={<LoginPage />} />
    <Route path="/register" element={<RegisterPage />} />

    <Route
      element={
        <ProtectedRoute>
          <AppShell />
        </ProtectedRoute>
      }
    >
      <Route path="/dashboard" element={<DashboardPage />} />
      <Route path="/advisor" element={<AdvisorPage />} />
      <Route path="/plan-review" element={<PlanReviewPage />} />
      <Route path="/library" element={<CourseLibraryPage />} />
      <Route path="/courses/:courseId" element={<CourseDetailsPage />} />
      <Route path="/my-learning" element={<MyLearningPage />} />
      <Route path="/classroom/:courseId" element={<ClassroomPage />} />
      <Route path="/notes" element={<NotesPage />} />
      <Route path="/progress" element={<ProgressPage />} />
      <Route path="/settings" element={<ProfileSettingsPage />} />
    </Route>

    <Route path="*" element={<Navigate to="/dashboard" replace />} />
  </Routes>
);

export const App: React.FC = () => (
  <AppStateProvider>
    <BrowserRouter>
      <AppRoutes />
    </BrowserRouter>
  </AppStateProvider>
);

export default App;
