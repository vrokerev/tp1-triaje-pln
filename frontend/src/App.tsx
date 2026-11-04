import { BrowserRouter, Navigate, Route, Routes } from 'react-router-dom'
import Foundation from './Foundation'
import { AuthProvider, Login, ProtectedArea } from './auth'
import './auth.css'

export default function App() {
  return (
    <BrowserRouter>
      <AuthProvider>
        <Routes>
          <Route path="/" element={<Login />} />
          <Route path="/ingresar" element={<Login />} />
          <Route path="/estado" element={<Foundation />} />
          <Route path="/verificacion" element={<ProtectedArea role="VERIFIER" />} />
          <Route path="/supervision" element={<ProtectedArea role="SUPERVISOR" />} />
          <Route path="/administracion" element={<ProtectedArea role="ADMIN" />} />
          <Route path="*" element={<Navigate to="/ingresar" replace />} />
        </Routes>
      </AuthProvider>
    </BrowserRouter>
  )
}
