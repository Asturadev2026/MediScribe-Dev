/**
 * @license
 * SPDX-License-Identifier: Apache-2.0
 */

import { BrowserRouter, Routes, Route, Navigate } from 'react-router-dom';
import { QueryClient, QueryClientProvider } from '@tanstack/react-query';
import { Sidebar } from './components/Sidebar';
import { TopBar } from './components/TopBar';
import { QueuePage } from './pages/QueuePage';
import { ConsultationPage } from './pages/ConsultationPage';
import { ReviewPage } from './pages/ReviewPage';
import { AdminPage } from './pages/AdminPage';

const queryClient = new QueryClient();

export default function App() {
  return (
    <QueryClientProvider client={queryClient}>
      <BrowserRouter>
        <div className="flex min-h-screen bg-surface">
          <Sidebar />
          <div className="flex-1 flex flex-col">
            <TopBar />
            <main className="ml-20 mt-16 flex-1 h-[calc(100vh-4rem)] overflow-hidden">
              <Routes>
                <Route path="/" element={<Navigate to="/queue" replace />} />
                <Route path="/queue" element={<QueuePage />} />
                <Route path="/consultation/:id" element={<ConsultationPage />} />
                <Route path="/review/:id" element={<ReviewPage />} />
                <Route path="/admin" element={<AdminPage />} />
                <Route path="*" element={<div className="p-8">404 - Not Found</div>} />
              </Routes>
            </main>
          </div>
        </div>
      </BrowserRouter>
    </QueryClientProvider>
  );
}
