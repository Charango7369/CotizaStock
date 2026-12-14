import { useState, useEffect } from 'react'
import { useNavigate } from 'react-router-dom'
import { cotizacionesApi } from '../services/api'
import { useAuth } from '../context/AuthContext'
import ProformaModal from '../components/ProformaModal'
import ConfigPlantillaModal from '../components/ConfigPlantillaModal'
import {
  FileText,
  Search,
  FileDown,
  Edit2,
  Copy,
  ShoppingCart,
  Settings,
  Plus,
  Trash2,
} from 'lucide-react'

const ESTADO_BADGES = {
  BORRADOR: 'bg-gray-100 text-gray-700',
  EMITIDA: 'bg-blue-100 text-blue-700',
  APROBADA: 'bg-green-100 text-green-700',
  RECHAZADA: 'bg-red-100 text-red-700',
  CONVERTIDA: 'bg-purple-100 text-purple-700',
}

export default function Cotizaciones() {
  const navigate = useNavigate()
  const { user } = useAuth()
  const isAdmin = user?.rol === 'admin' || user?.rol === 'superadmin'

  const [cotizaciones, setCotizaciones] = useState([])
  const [loading, setLoading] = useState(true)
  const [busqueda, setBusqueda] = useState('')
  const [estadoFiltro, setEstadoFiltro] = useState('')
  const [descargandoId, setDescargandoId] = useState(null)

  const [modalProformaOpen, setModalProformaOpen] = useState(false)
  const [cotizacionEditar, setCotizacionEditar] = useState(null)
  const [modalConfigOpen, setModalConfigOpen] = useState(false)

  useEffect(() => {
    const timer = setTimeout(() => {
      cargarCotizaciones()
    }, 250)
    return () => clearTimeout(timer)
  }, [busqueda, estadoFiltro])

  const cargarCotizaciones = async () => {
    setLoading(true)
    try {
      const data = await cotizacionesApi.getCotizaciones({
        busqueda,
        estado: estadoFiltro,
      })
      setCotizaciones(data.items || [])
    } catch (err) {
      console.error('Error cargando proformas:', err)
    } finally {
      setLoading(false)
    }
  }

  const handleDescargarOdt = async (cot) => {
    setDescargandoId(cot.id)
    try {
      await cotizacionesApi.descargarOdt(cot.id, cot.codigo)
    } catch (err) {
      alert(err.message || 'No se pudo descargar el archivo .odt')
    } finally {
      setDescargandoId(null)
    }
  }

  const handleDuplicar = async (cot) => {
    try {
      const nueva = await cotizacionesApi.duplicarCotizacion(cot.id)
      await cargarCotizaciones()
      setCotizacionEditar(nueva)
      setModalProformaOpen(true)
    } catch (err) {
      alert(err.message || 'No se pudo duplicar la proforma')
    }
  }

  const handleEliminar = async (cot) => {
    if (!confirm(`¿Eliminar la proforma No. ${cot.codigo} de ${cot.cliente_nombre}?`)) return
    try {
      await cotizacionesApi.deleteCotizacion(cot.id)
      cargarCotizaciones()
    } catch (err) {
      alert(err.message || 'Error al eliminar')
    }
  }

  const handleLlevarAlPOS = (cot) => {
    const itemsCatalogo = (cot.detalles || []).filter((d) => Boolean(d.variante_id))
    if (itemsCatalogo.length === 0) {
      alert('Esta proforma solo contiene ítems libres sin producto de catálogo vinculado.')
      return
    }
    navigate('/pos', {
      state: {
        cotizacionParaVenta: cot,
      },
    })
  }

  return (
    <div className="space-y-6">
      {/* Encabezado */}
      <div className="flex flex-col sm:flex-row sm:items-center sm:justify-between gap-4">
        <div>
          <h1 className="text-2xl font-bold text-gray-900">Proformas y Cotizaciones (.odt)</h1>
          <p className="text-gray-500 text-sm">
            Historial de ofertas comerciales editables en LibreOffice Writer (no descuentan stock).
          </p>
        </div>

        <div className="flex flex-wrap items-center gap-2">
          {isAdmin && (
            <button
              onClick={() => setModalConfigOpen(true)}
              className="btn btn-secondary flex items-center gap-2"
            >
              <Settings className="w-4 h-4" />
              Plantilla y Marca de Agua
            </button>
          )}
          <button
            onClick={() => navigate('/pos')}
            className="btn btn-primary flex items-center gap-2"
          >
            <Plus className="w-4 h-4" />
            Armar desde POS
          </button>
        </div>
      </div>

      {/* Filtros */}
      <div className="flex flex-col sm:flex-row gap-3">
        <div className="relative flex-1">
          <Search className="absolute left-3 top-1/2 -translate-y-1/2 w-5 h-5 text-gray-400" />
          <input
            type="text"
            value={busqueda}
            onChange={(e) => setBusqueda(e.target.value)}
            placeholder="Buscar por No. (2026/1001), cliente o título de proyecto..."
            className="input pl-10"
          />
        </div>
        <select
          value={estadoFiltro}
          onChange={(e) => setEstadoFiltro(e.target.value)}
          className="input sm:w-48"
        >
          <option value="">Todos los estados</option>
          <option value="BORRADOR">Borrador</option>
          <option value="EMITIDA">Emitida</option>
          <option value="APROBADA">Aprobada</option>
          <option value="RECHAZADA">Rechazada</option>
          <option value="CONVERTIDA">Convertida en venta</option>
        </select>
      </div>

      {/* Tabla de Proformas */}
      {loading ? (
        <div className="flex justify-center py-14">
          <div className="animate-spin rounded-full h-10 w-10 border-b-2 border-primary-600" />
        </div>
      ) : cotizaciones.length === 0 ? (
        <div className="card text-center py-12 space-y-3">
          <FileText className="w-14 h-14 text-gray-300 mx-auto" />
          <p className="text-gray-600 font-medium">Aún no hay proformas registradas</p>
          <p className="text-xs text-gray-400">
            Elige productos en el POS igual que en una venta y pulsa &ldquo;Cotizar (.odt)&rdquo;.
          </p>
          <button onClick={() => navigate('/pos')} className="btn btn-primary mt-2">
            Ir al POS a Cotizar
          </button>
        </div>
      ) : (
        <div className="card p-0 overflow-hidden">
          <div className="overflow-x-auto">
            <table className="w-full text-sm">
              <thead className="bg-gray-50 border-b text-xs uppercase text-gray-600">
                <tr>
                  <th className="px-4 py-3 text-left">No. Proforma</th>
                  <th className="px-4 py-3 text-left">Cliente / Localidad</th>
                  <th className="px-4 py-3 text-left">Proyecto / Kit</th>
                  <th className="px-4 py-3 text-center">Ítems</th>
                  <th className="px-4 py-3 text-right">Total Oferta</th>
                  <th className="px-4 py-3 text-center">Estado</th>
                  <th className="px-4 py-3 text-right">Acciones</th>
                </tr>
              </thead>
              <tbody className="divide-y">
                {cotizaciones.map((cot) => (
                  <tr key={cot.id} className="hover:bg-gray-50">
                    <td className="px-4 py-3 font-bold text-indigo-700 whitespace-nowrap">
                      {cot.codigo}
                      <div className="text-[11px] font-normal text-gray-400">
                        {new Date(cot.created_at).toLocaleDateString('es-BO')}
                      </div>
                    </td>
                    <td className="px-4 py-3">
                      <div className="font-medium text-gray-900">{cot.cliente_nombre}</div>
                      {cot.localidad && (
                        <div className="text-xs text-gray-500">{cot.localidad}</div>
                      )}
                    </td>
                    <td className="px-4 py-3 font-medium text-gray-800">
                      {cot.titulo_proyecto}
                    </td>
                    <td className="px-4 py-3 text-center text-gray-600">
                      {cot.detalles?.length || 0}
                    </td>
                    <td className="px-4 py-3 text-right font-bold text-gray-900 whitespace-nowrap">
                      Bs. {Number(cot.total).toLocaleString('es-BO', { minimumFractionDigits: 2 })}
                    </td>
                    <td className="px-4 py-3 text-center">
                      <span
                        className={`px-2.5 py-0.5 rounded-full text-xs font-semibold ${
                          ESTADO_BADGES[cot.estado] || 'bg-gray-100 text-gray-700'
                        }`}
                      >
                        {cot.estado}
                      </span>
                    </td>
                    <td className="px-4 py-3">
                      <div className="flex items-center justify-end gap-1.5">
                        <button
                          onClick={() => handleDescargarOdt(cot)}
                          disabled={descargandoId === cot.id}
                          className="btn bg-indigo-50 hover:bg-indigo-100 text-indigo-700 text-xs py-1.5 px-2.5 rounded-lg inline-flex items-center gap-1 font-medium"
                          title="Descargar .odt para LibreOffice Writer"
                        >
                          <FileDown className="w-4 h-4" />
                          {descargandoId === cot.id ? '...' : '.ODT'}
                        </button>
                        <button
                          onClick={() => {
                            setCotizacionEditar(cot)
                            setModalProformaOpen(true)
                          }}
                          className="p-1.5 text-gray-500 hover:text-primary-600 hover:bg-primary-50 rounded-lg"
                          title="Editar proforma"
                        >
                          <Edit2 className="w-4 h-4" />
                        </button>
                        <button
                          onClick={() => handleDuplicar(cot)}
                          className="p-1.5 text-gray-500 hover:text-indigo-600 hover:bg-indigo-50 rounded-lg"
                          title="Duplicar proforma para otro cliente"
                        >
                          <Copy className="w-4 h-4" />
                        </button>
                        <button
                          onClick={() => handleLlevarAlPOS(cot)}
                          className="p-1.5 text-gray-500 hover:text-green-600 hover:bg-green-50 rounded-lg"
                          title="Cargar productos al POS para vender"
                        >
                          <ShoppingCart className="w-4 h-4" />
                        </button>
                        {isAdmin && (
                          <button
                            onClick={() => handleEliminar(cot)}
                            className="p-1.5 text-gray-400 hover:text-red-600 hover:bg-red-50 rounded-lg"
                            title="Eliminar proforma"
                          >
                            <Trash2 className="w-4 h-4" />
                          </button>
                        )}
                      </div>
                    </td>
                  </tr>
                ))}
              </tbody>
            </table>
          </div>
        </div>
      )}

      {modalProformaOpen && (
        <ProformaModal
          cotizacionExistente={cotizacionEditar}
          onClose={() => {
            setModalProformaOpen(false)
            setCotizacionEditar(null)
          }}
          onSuccess={() => cargarCotizaciones()}
        />
      )}

      {modalConfigOpen && (
        <ConfigPlantillaModal
          onClose={() => setModalConfigOpen(false)}
        />
      )}
    </div>
  )
}
