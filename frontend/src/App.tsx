import { BrowserRouter, Navigate, Route, Routes } from 'react-router-dom'
import Foundation from './Foundation'
import { AuthProvider, Login, ProtectedArea } from './auth'
import './auth.css'
import './ui/ui.css'

export default function App() {
  return (
    <BrowserRouter>
      <AuthProvider>
        <Routes>
          <Route path="/" element={<Login />} />
          <Route path="/ingresar" element={<Login />} />
          <Route path="/estado" element={<Foundation />} />
          <Route path="/inicio" element={<ProtectedArea view="inicio" />} />
          <Route path="/bandeja" element={<ProtectedArea view="bandeja" />} />
          <Route path="/nuevo-analisis" element={<ProtectedArea role="VERIFIER" view="nuevo-analisis" />} />
          <Route path="/contenidos/:contentId" element={<ProtectedArea role="VERIFIER" view="content-detail" />} />
          <Route path="/procesamiento" element={<ProtectedArea view="procesamiento" />} />
          <Route path="/resultado" element={<ProtectedArea view="resultado" />} />
          <Route path="/historial" element={<ProtectedArea view="historial" />} />
          <Route path="/verificacion" element={<ProtectedArea role="VERIFIER" />} />
          <Route path="/supervision" element={<ProtectedArea role="SUPERVISOR" />} />
          <Route path="/administracion" element={<ProtectedArea role="ADMIN" />} />
          <Route path="*" element={<Navigate to="/ingresar" replace />} />
        </Routes>
      </AuthProvider>
    </BrowserRouter>
  )
}
