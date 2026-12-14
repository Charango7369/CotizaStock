import { useState } from 'react'
import { Outlet, NavLink, useNavigate } from 'react-router-dom'
import { useAuth } from '../context/AuthContext'
import { OfflineBanner } from '../services/useOnlineStatus'
import {
  LayoutDashboard,
  Package,
  Tags,
  ShoppingCart,
  Receipt,
  BarChart3,
  Menu,
  X,
  LogOut,
  User,
  Store,
  ArrowLeftRight,
  Truck,
  Building2,
  Warehouse,
  AlertTriangle,
  TrendingUp,
  CreditCard,
  FileText
} from 'lucide-react'

const navigation = [
  { name: 'Dashboard', href: '/', icon: LayoutDashboard },
  { name: 'POS / Cotizador', href: '/pos', icon: ShoppingCart },
  { name: 'Proformas (.odt)', href: '/cotizaciones', icon: FileText },
  { name: 'Productos', href: '/productos', icon: Package },
  { name: 'Categorías', href: '/categorias', icon: Tags },
  { name: 'Almacenes', href: '/almacenes', icon: Warehouse },
  { name: 'Movimientos', href: '/movimientos', icon: ArrowLeftRight },
  { name: 'Vencimientos', href: '/vencimientos', icon: AlertTriangle },
  { name: 'Proveedores', href: '/proveedores', icon: Truck },
  { name: 'Ventas', href: '/ventas', icon: Receipt },
  { name: 'Cartera', href: '/cartera', icon: CreditCard },
  { name: 'Reportes', href: '/reportes', icon: BarChart3 },
  { name: 'Stock Actual', href: '/reportes/stock-actual', icon: Package },
  { name: 'Financiero', href: '/financiero', icon: TrendingUp },
]

// Items que solo aparecen para superadmin (gestión de plataforma)
const superadminNavigation = [
  { name: 'Admin plataforma', href: '/admin/negocios', icon: Building2 },
]

export default function Layout() {
  const [sidebarOpen, setSidebarOpen] = useState(false)
  const { user, logout } = useAuth()
  const navigate = useNavigate()

  const isSuperadmin = user?.rol === 'superadmin'
  const navItems = isSuperadmin ? [...navigation, ...superadminNavigation] : navigation

  const handleLogout = () => {
    logout()
    navigate('/login')
  }

  return (
    <div className="min-h-screen bg-gray-50">
      {/* Mobile sidebar backdrop */}
      {sidebarOpen && (
        <div
          className="fixed inset-0 bg-gray-900/50 z-40 lg:hidden"
          onClick={() => setSidebarOpen(false)}
        />
      )}

      {/* Sidebar */}
      <aside className={`
        fixed top-0 left-0 z-50 h-full w-64 bg-white border-r border-gray-200
        transform transition-transform duration-200 ease-in-out
        flex flex-col
        lg:translate-x-0
        ${sidebarOpen ? 'translate-x-0' : '-translate-x-full'}
      `}>
        {/* Logo */}
        <div className="flex items-center justify-between h-16 px-4 border-b border-gray-200 shrink-0">
          <div className="flex items-center gap-2">
            {/* Reemplazo del componente <Store /> por la etiqueta <img> */}
            <img 
              src="/icons/Logo_32_Apolo_Digital.png" 
              alt="Logo Apolo Digital" 
              className="w-8 h-8 object-contain" 
            />
            <span className="text-xl font-bold text-gray-900">CotizaStock</span>
          </div>
          <button
            onClick={() => setSidebarOpen(false)}
            className="lg:hidden p-2 rounded-lg hover:bg-gray-100"
          >
            <X className="w-5 h-5" />
          </button>
        </div>

        {/* Navigation */}
        <nav className="p-4 space-y-1 flex-grow overflow-y-auto">
          {navItems.map((item) => (
            <NavLink
              key={item.name}
              to={item.href}
              onClick={() => setSidebarOpen(false)}
              className={({ isActive }) => `
                flex items-center gap-3 px-3 py-2.5 rounded-lg font-medium transition-colors
                ${isActive
                  ? 'bg-primary-50 text-primary-700'
                  : 'text-gray-600 hover:bg-gray-100 hover:text-gray-900'
                }
              `}
            >
              <item.icon className="w-5 h-5" />
              {item.name}
            </NavLink>
          ))}
        </nav>

        {/* User info blindado contra colapsos de Flexbox */}
        <div className="mt-auto shrink-0 w-full p-4 border-t border-gray-200 bg-white">
          <div className="flex items-center gap-3 mb-3">
            <div className="w-10 h-10 rounded-full bg-primary-100 flex items-center justify-center shrink-0">
              <User className="w-5 h-5 text-primary-600" />
            </div>
            <div className="flex-1 min-w-0">
              <p className="text-sm font-medium text-gray-900 truncate">
                {user?.nombre || 'Cargando...'}
              </p>
              <p className="text-xs text-gray-500 truncate">
                {user?.email || ''}
              </p>
            </div>
          </div>
          <button
            onClick={handleLogout}
            className="w-full flex items-center justify-center gap-2 px-3 py-2 text-sm font-medium text-red-600 rounded-lg hover:bg-red-50 transition-colors"
          >
            <LogOut className="w-4 h-4" />
            Cerrar sesión
          </button>
        </div>
      </aside>

      {/* Main content */}
      <div className="lg:pl-64">
        {/* Top bar */}
        <header className="sticky top-0 z-30 h-16 bg-white border-b border-gray-200 flex items-center px-4 lg:px-6">
          <button
            onClick={() => setSidebarOpen(true)}
            className="lg:hidden p-2 rounded-lg hover:bg-gray-100 mr-4"
          >
            <Menu className="w-6 h-6" />
          </button>
          <h1 className="text-lg font-semibold text-gray-900">
            Sistema de Inventarios
          </h1>
        </header>

        {/* Page content */}
        <main className="p-4 lg:p-6">
          <Outlet />
        </main>
      </div>

      {/* Banner de estado offline */}
      <OfflineBanner />
    </div>
  )
}