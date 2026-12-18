import { BrowserRouter, Navigate, Route, Routes } from "react-router-dom";
import { Layout } from "./components/Layout";
import { WorkspaceProvider } from "./context/WorkspaceContext";
import { AnalysisPage } from "./pages/AnalysisPage";
import { ChatbotPage } from "./pages/ChatbotPage";
import { ComparisonPage } from "./pages/ComparisonPage";
import { DashboardPage } from "./pages/DashboardPage";
import { ImportantTopicsPage } from "./pages/ImportantTopicsPage";
import { QuestionGeneratorPage } from "./pages/QuestionGeneratorPage";
import { SettingsPage } from "./pages/SettingsPage";
import { StudyPlannerPage } from "./pages/StudyPlannerPage";
import { SummariesPage } from "./pages/SummariesPage";
import { UploadPage } from "./pages/UploadPage";

export function App() {
  return (
    <BrowserRouter>
      <WorkspaceProvider>
        <Layout>
          <Routes>
            <Route path="/" element={<DashboardPage />} />
            <Route path="/upload" element={<UploadPage />} />
            <Route path="/analysis" element={<AnalysisPage />} />
            <Route path="/summaries" element={<SummariesPage />} />
            <Route path="/important" element={<ImportantTopicsPage />} />
            <Route path="/questions" element={<QuestionGeneratorPage />} />
            <Route path="/planner" element={<StudyPlannerPage />} />
            <Route path="/chat" element={<ChatbotPage />} />
            <Route path="/compare" element={<ComparisonPage />} />
            <Route path="/settings" element={<SettingsPage />} />
            <Route path="*" element={<Navigate to="/" replace />} />
          </Routes>
        </Layout>
      </WorkspaceProvider>
    </BrowserRouter>
  );
}

export default App;
