import { useState, useEffect } from 'react'
import { cotizacionesApi, ventasApi, mediaApi, resolveMediaUrl } from '../services/api'
import {
  X,
  FileDown,
  Save,
  Plus,
  Trash2,
  ArrowUp,
  ArrowDown,
  Upload,
  Image as ImageIcon,
  Wand2,
} from 'lucide-react'

function construirIntroSugerida(titulo, localidad) {
  const t = (titulo || 'el sistema propuesto').trim().toLowerCase()
  const loc = (localidad || '').trim()
  return `Le envío la siguiente propuesta que incluye equipos, instalación y soporte técnico para ${t} para su domicilio${loc ? ` en ${loc}` : ''}.`
}

export default function ProformaModal({
  cotizacionExistente = null,
  initialItems = [],
  almacenId = null,
  onClose,
  onSuccess,
}) {
  const esEdicion = Boolean(cotizacionExistente?.id)
  const [loadingInit, setLoadingInit] = useState(true)
  const [procesando, setProcesando] = useState(false)
  const [clientes, setClientes] = useState([])
  const [introEditadoManual, setIntroEditadoManual] = useState(esEdicion)
  const [uploadingRowIdx, setUploadingRowIdx] = useState(null)

  const [form, setForm] = useState({
    codigo: cotizacionExistente?.codigo || '',
    estado: cotizacionExistente?.estado || 'EMITIDA',
    cliente_id: cotizacionExistente?.cliente_id || '',
    cliente_nombre: cotizacionExistente?.cliente_nombre || '',
    cliente_nit: cotizacionExistente?.cliente_nit || '',
    cliente_telefono: cotizacionExistente?.cliente_telefono || '',
    localidad: cotizacionExistente?.localidad ?? 'Apolo',
    saludo: cotizacionExistente?.saludo ?? 'Distinguido Sr:',
    titulo_proyecto: cotizacionExistente?.titulo_proyecto || '',
    parrafo_intro: cotizacionExistente?.parrafo_intro || '',
    subtitulo_caracteristicas:
      cotizacionExistente?.subtitulo_caracteristicas ??
      'El sistema cuenta con las siguientes características:',
    descuento: cotizacionExistente?.descuento ?? 0,
    nota_tecnica: cotizacionExistente?.nota_tecnica ?? '',
    marca: cotizacionExistente?.marca ?? '',
    garantia_servicio: cotizacionExistente?.garantia_servicio ?? '12 Meses.',
    tiempo_entrega: cotizacionExistente?.tiempo_entrega ?? '4 días Hábiles',
    forma_pago: cotizacionExistente?.forma_pago ?? 'al contado una vez concluido la instalación.',
    duracion_oferta: cotizacionExistente?.duracion_oferta ?? '30 días.',
    lugar_entrega: cotizacionExistente?.lugar_entrega ?? 'Domicilio del cliente.',
    moneda_texto: cotizacionExistente?.moneda_texto ?? 'Expresados en Bolivianos.',
    despedida: cotizacionExistente?.despedida ?? 'Un Cordial Saludo.',
    firmante_nombre: cotizacionExistente?.firmante_nombre ?? '',
    firmante_cargo: cotizacionExistente?.firmante_cargo ?? 'INGENIERO DE PROYECTOS',
  })

  const [lineas, setLineas] = useState(() => {
    if (cotizacionExistente?.detalles?.length) {
      return cotizacionExistente.detalles.map((d) => ({
        key: d.id || `${Math.random()}`,
        variante_id: d.variante_id || null,
        producto_nombre: d.producto_nombre || '',
        variante_sku: d.variante_sku || '',
        descripcion: d.descripcion || d.producto_nombre || '',
        foto_url: d.foto_url || '',
        es_servicio: Boolean(d.es_servicio),
        cantidad: Number(d.cantidad) || 1,
        precio_unitario: Number(d.precio_unitario) || 0,
      }))
    }
    return initialItems.map((item) => ({
      key: `${item.variante_id || item.id}-${Math.random()}`,
      variante_id: item.variante_id || null,
      producto_nombre: item.nombre || item.producto_nombre || '',
      variante_sku: item.sku || item.variante_sku || '',
      descripcion: (item.descripcion && item.descripcion.trim()) ? item.descripcion : (item.nombre || ''),
      foto_url: item.foto_url || '',
      es_servicio: Boolean(item.es_servicio),
      cantidad: Number(item.cantidad) > 0 ? Number(item.cantidad) : 1,
      precio_unitario: Number(item.precio ?? item.precio_unitario ?? 0),
    }))
  })

  useEffect(() => {
    const inicializar = async () => {
      try {
        const promesas = [ventasApi.getClientes().catch(() => [])]
        if (!esEdicion) {
          promesas.push(cotizacionesApi.getConfiguracion())
          promesas.push(cotizacionesApi.getSiguienteNumero())
        }
        const [listaClientes, cfg, sig] = await Promise.all(promesas)
        setClientes(Array.isArray(listaClientes) ? listaClientes : listaClientes?.items || [])

        if (!esEdicion && cfg) {
          setForm((prev) => {
            const loc = cfg.localidad_default ?? 'Apolo'
            return {
              ...prev,
              codigo: sig?.codigo || prev.codigo,
              localidad: loc,
              saludo: cfg.saludo_default ?? 'Distinguido Sr:',
              subtitulo_caracteristicas:
                cfg.subtitulo_caracteristicas_default ??
                'El sistema cuenta con las siguientes características:',
              nota_tecnica: cfg.nota_tecnica_default ?? '',
              marca: cfg.marca_default ?? '',
              garantia_servicio: cfg.garantia_servicio_default ?? '',
              tiempo_entrega: cfg.tiempo_entrega_default ?? '',
              forma_pago: cfg.forma_pago_default ?? '',
              duracion_oferta: cfg.duracion_oferta_default ?? '',
              lugar_entrega: cfg.lugar_entrega_default ?? '',
              moneda_texto: cfg.moneda_texto_default ?? '',
              despedida: cfg.despedida_default ?? 'Un Cordial Saludo.',
              firmante_nombre: cfg.firmante_nombre_default ?? '',
              firmante_cargo: cfg.firmante_cargo_default ?? 'INGENIERO DE PROYECTOS',
              parrafo_intro: construirIntroSugerida(prev.titulo_proyecto, loc),
            }
          })
        }
      } catch (err) {
        console.error('Error inicializando modal de proforma:', err)
      } finally {
        setLoadingInit(false)
      }
    }
    inicializar()
  }, [esEdicion])

  const handleTituloOLocalidad = (field, value) => {
    setForm((prev) => {
      const next = { ...prev, [field]: value }
      if (!introEditadoManual) {
        next.parrafo_intro = construirIntroSugerida(next.titulo_proyecto, next.localidad)
      }
      return next
    })
  }

  const handleSeleccionarCliente = (clienteId) => {
    if (!clienteId) {
      setForm((prev) => ({ ...prev, cliente_id: '' }))
      return
    }
    const found = clientes.find((c) => c.id === clienteId)
    if (found) {
      setForm((prev) => ({
        ...prev,
        cliente_id: found.id,
        cliente_nombre: found.nombre,
        cliente_nit: found.nit || prev.cliente_nit || '',
        cliente_telefono: found.telefono || prev.cliente_telefono || '',
      }))
    }
  }

  const actualizarLinea = (index, campo, valor) => {
    setLineas((prev) =>
      prev.map((ln, idx) => (idx === index ? { ...ln, [campo]: valor } : ln))
    )
  }

  const moverLinea = (index, direccion) => {
    const nuevoIdx = index + direccion
    if (nuevoIdx < 0 || nuevoIdx >= lineas.length) return
    setLineas((prev) => {
      const copia = [...prev]
      const [item] = copia.splice(index, 1)
      copia.splice(nuevoIdx, 0, item)
      return copia
    })
  }

  const eliminarLinea = (index) => {
    if (lineas.length <= 1) {
      alert('La proforma debe tener al menos un ítem')
      return
    }
    setLineas((prev) => prev.filter((_, idx) => idx !== index))
  }

  const agregarLineaLibre = () => {
    setLineas((prev) => [
      ...prev,
      {
        key: `libre-${Date.now()}`,
        variante_id: null,
        producto_nombre: 'MONTAJE, INSTALACIÓN Y MANO DE OBRA',
        variante_sku: '',
        descripcion:
          'MONTAJE, INSTALACIÓN Y MANO DE OBRA\nDETALLE:\n- Diseño e Instalación del cableado.\nINCLUYE:\n- Material eléctrico y accesorios.',
        foto_url: '',
        es_servicio: true,
        cantidad: 1,
        precio_unitario: 0,
      },
    ])
  }

  const handleSubirFotoFila = async (index, e) => {
    const file = e.target.files?.[0]
    if (!file) return
    setUploadingRowIdx(index)
    try {
      const res = await mediaApi.uploadImagen(file, false)
      actualizarLinea(index, 'foto_url', res.url)
    } catch (err) {
      alert(err.message || 'No se pudo subir la imagen')
    } finally {
      setUploadingRowIdx(null)
      e.target.value = ''
    }
  }

  const subtotal = lineas.reduce(
    (acc, ln) => acc + (Number(ln.cantidad) || 0) * (Number(ln.precio_unitario) || 0),
    0
  )
  const descuentoNum = Math.max(0, Number(form.descuento) || 0)
  const totalOferta = Math.max(0, subtotal - descuentoNum)

  const guardarProforma = async (descargarArchivoOdt = true) => {
    if (!form.cliente_nombre.trim()) {
      alert('Ingresa el nombre del cliente para la proforma')
      return
    }
    if (!form.titulo_proyecto.trim()) {
      alert('Ingresa el título del proyecto o kit (ej: KIT DE VIDEOPORTERO)')
      return
    }
    if (lineas.length === 0) {
      alert('Agrega al menos un producto o servicio')
      return
    }

    setProcesando(true)
    try {
      const payload = {
        codigo: form.codigo?.trim() || null,
        estado: form.estado || 'EMITIDA',
        almacen_id: almacenId || cotizacionExistente?.almacen_id || null,
        cliente_id: form.cliente_id || null,
        cliente_nombre: form.cliente_nombre.trim(),
        cliente_nit: form.cliente_nit?.trim() || null,
        cliente_telefono: form.cliente_telefono?.trim() || null,
        localidad: form.localidad?.trim() || null,
        saludo: form.saludo?.trim() || null,
        titulo_proyecto: form.titulo_proyecto.trim(),
        parrafo_intro: form.parrafo_intro?.trim() || null,
        subtitulo_caracteristicas: form.subtitulo_caracteristicas?.trim() || null,
        descuento: descuentoNum,
        nota_tecnica: form.nota_tecnica?.trim() || null,
        marca: form.marca?.trim() || null,
        garantia_servicio: form.garantia_servicio?.trim() || null,
        tiempo_entrega: form.tiempo_entrega?.trim() || null,
        forma_pago: form.forma_pago?.trim() || null,
        duracion_oferta: form.duracion_oferta?.trim() || null,
        lugar_entrega: form.lugar_entrega?.trim() || null,
        moneda_texto: form.moneda_texto?.trim() || null,
        despedida: form.despedida?.trim() || null,
        firmante_nombre: form.firmante_nombre?.trim() || null,
        firmante_cargo: form.firmante_cargo?.trim() || null,
        detalles: lineas.map((ln, idx) => ({
          orden: idx + 1,
          variante_id: ln.variante_id || null,
          producto_nombre:
            (ln.producto_nombre || ln.descripcion.split('\n')[0] || `Ítem ${idx + 1}`).trim(),
          variante_sku: ln.variante_sku || null,
          descripcion: (ln.descripcion || ln.producto_nombre || '').trim(),
          foto_url: ln.foto_url || null,
          es_servicio: Boolean(ln.es_servicio),
          cantidad: Number(ln.cantidad) > 0 ? Number(ln.cantidad) : 1,
          precio_unitario: Number(ln.precio_unitario) >= 0 ? Number(ln.precio_unitario) : 0,
          descuento_linea: 0,
        })),
      }

      const guardada = esEdicion
        ? await cotizacionesApi.updateCotizacion(cotizacionExistente.id, payload)
        : await cotizacionesApi.createCotizacion(payload)

      if (descargarArchivoOdt) {
        await cotizacionesApi.descargarOdt(guardada.id, guardada.codigo)
      }

      onSuccess?.(guardada, descargarArchivoOdt)
      onClose()
    } catch (err) {
      alert(err.message || 'Error al procesar la proforma')
    } finally {
      setProcesando(false)
    }
  }

  return (
    <div className="fixed inset-0 bg-gray-900/60 z-50 flex items-center justify-center p-3 sm:p-4">
      <div className="bg-white rounded-xl shadow-2xl w-full max-w-5xl max-h-[94vh] flex flex-col">
        {/* Cabecera Modal */}
        <div className="flex items-center justify-between px-6 py-4 border-b bg-indigo-50/70 rounded-t-xl">
          <div>
            <h2 className="text-lg font-bold text-gray-900">
              {esEdicion ? `Editar Proforma No. ${form.codigo}` : 'Generar Proforma Editable (.odt LibreOffice Writer)'}
            </h2>
            <p className="text-xs text-gray-600">
              No descuenta stock. Genera el archivo .odt con tabla, fotografías, marca de agua y condiciones comerciales.
            </p>
          </div>
          <button onClick={onClose} className="p-2 hover:bg-white rounded-lg">
            <X className="w-5 h-5" />
          </button>
        </div>

        {loadingInit ? (
          <div className="p-14 flex justify-center">
            <div className="animate-spin rounded-full h-10 w-10 border-b-2 border-primary-600" />
          </div>
        ) : (
          <div className="p-6 overflow-y-auto space-y-6 flex-1">
            {/* 1. Datos de Encabezado y Cliente */}
            <div className="grid grid-cols-1 md:grid-cols-4 gap-4">
              <div>
                <label className="block text-xs font-semibold text-gray-700 mb-1">
                  No. Proforma (YYYY/NNNN)
                </label>
                <input
                  type="text"
                  value={form.codigo}
                  onChange={(e) => setForm({ ...form, codigo: e.target.value })}
                  placeholder="2026/1001"
                  className="input font-semibold"
                />
              </div>

              <div>
                <label className="block text-xs font-semibold text-gray-700 mb-1">
                  Cargar cliente registrado (opcional)
                </label>
                <select
                  value={form.cliente_id}
                  onChange={(e) => handleSeleccionarCliente(e.target.value)}
                  className="input"
                >
                  <option value="">-- Escribir manualmente --</option>
                  {clientes.map((c) => (
                    <option key={c.id} value={c.id}>
                      {c.nombre} {c.nit ? `(${c.nit})` : ''}
                    </option>
                  ))}
                </select>
              </div>

              <div>
                <label className="block text-xs font-semibold text-gray-700 mb-1">
                  Nombre del Cliente *
                </label>
                <input
                  type="text"
                  value={form.cliente_nombre}
                  onChange={(e) => setForm({ ...form, cliente_nombre: e.target.value })}
                  placeholder="Ej: JORGE BASCOPE"
                  className="input"
                  required
                />
              </div>

              <div>
                <label className="block text-xs font-semibold text-gray-700 mb-1">
                  Localidad
                </label>
                <input
                  type="text"
                  value={form.localidad}
                  onChange={(e) => handleTituloOLocalidad('localidad', e.target.value)}
                  placeholder="Ej: Apolo"
                  className="input"
                />
              </div>
            </div>

            {/* Título del Kit/Proyecto e Introducción */}
            <div className="grid grid-cols-1 md:grid-cols-3 gap-4">
              <div>
                <label className="block text-xs font-semibold text-gray-700 mb-1">
                  Título de la Tabla / Proyecto *
                </label>
                <input
                  type="text"
                  value={form.titulo_proyecto}
                  onChange={(e) => handleTituloOLocalidad('titulo_proyecto', e.target.value)}
                  placeholder="Ej: KIT DE VIDEOPORTERO"
                  className="input uppercase font-semibold"
                  required
                />
              </div>
              <div>
                <label className="block text-xs font-semibold text-gray-700 mb-1">Saludo</label>
                <input
                  type="text"
                  value={form.saludo}
                  onChange={(e) => setForm({ ...form, saludo: e.target.value })}
                  className="input"
                />
              </div>
              <div>
                <label className="block text-xs font-semibold text-gray-700 mb-1">Estado</label>
                <select
                  value={form.estado}
                  onChange={(e) => setForm({ ...form, estado: e.target.value })}
                  className="input"
                >
                  <option value="BORRADOR">Borrador</option>
                  <option value="EMITIDA">Emitida</option>
                  <option value="APROBADA">Aprobada por cliente</option>
                  <option value="RECHAZADA">Rechazada</option>
                </select>
              </div>
            </div>

            <div>
              <div className="flex items-center justify-between mb-1">
                <label className="block text-xs font-semibold text-gray-700">
                  Párrafo introductorio de la propuesta
                </label>
                <button
                  type="button"
                  onClick={() => {
                    setIntroEditadoManual(false)
                    setForm((prev) => ({
                      ...prev,
                      parrafo_intro: construirIntroSugerida(prev.titulo_proyecto, prev.localidad),
                    }))
                  }}
                  className="text-xs text-indigo-600 hover:underline inline-flex items-center gap-1"
                >
                  <Wand2 className="w-3.5 h-3.5" />
                  Autogenerar según título y localidad
                </button>
              </div>
              <textarea
                rows={2}
                value={form.parrafo_intro}
                onChange={(e) => {
                  setIntroEditadoManual(true)
                  setForm({ ...form, parrafo_intro: e.target.value })
                }}
                className="input text-sm"
              />
            </div>

            {/* 2. Tabla Editable de Ítems (ITEMS | DESCRIPCION | MODELO | CANTIDAD | COSTO UNIT. | TOTAL) */}
            <div className="border rounded-xl overflow-hidden">
              <div className="bg-gray-50 px-4 py-2.5 border-b flex items-center justify-between">
                <span className="text-sm font-bold text-gray-800">
                  Ítems de la Proforma ({lineas.length})
                </span>
                <button
                  type="button"
                  onClick={agregarLineaLibre}
                  className="btn btn-secondary text-xs py-1 px-2.5 inline-flex items-center gap-1"
                >
                  <Plus className="w-3.5 h-3.5" />
                  Agregar mano de obra / ítem libre
                </button>
              </div>

              <div className="overflow-x-auto">
                <table className="w-full text-sm">
                  <thead className="bg-gray-100 text-xs uppercase text-gray-700">
                    <tr>
                      <th className="px-2 py-2 text-center w-14">Ítem</th>
                      <th className="px-3 py-2 text-left">Descripción técnica / Viñetas (.odt)</th>
                      <th className="px-3 py-2 text-center w-28">Modelo (Foto)</th>
                      <th className="px-2 py-2 text-right w-24">Cantidad</th>
                      <th className="px-2 py-2 text-right w-28">Costo Unit.</th>
                      <th className="px-3 py-2 text-right w-28">Costo Total</th>
                      <th className="px-2 py-2 text-center w-20">Orden</th>
                    </tr>
                  </thead>
                  <tbody className="divide-y">
                    {lineas.map((ln, idx) => {
                      const sub = (Number(ln.cantidad) || 0) * (Number(ln.precio_unitario) || 0)
                      const imgSrc = resolveMediaUrl(ln.foto_url)
                      return (
                        <tr key={ln.key} className="align-top hover:bg-gray-50/50">
                          <td className="px-2 py-3 text-center font-semibold text-gray-700">
                            {idx + 1}
                          </td>
                          <td className="px-3 py-2 space-y-1">
                            <textarea
                              rows={3}
                              value={ln.descripcion}
                              onChange={(e) => actualizarLinea(idx, 'descripcion', e.target.value)}
                              className="input text-xs font-mono py-1.5"
                              placeholder="• Especificación 1&#10;• Especificación 2"
                            />
                            <label className="inline-flex items-center gap-1.5 text-[11px] text-gray-500">
                              <input
                                type="checkbox"
                                checked={ln.es_servicio}
                                onChange={(e) => actualizarLinea(idx, 'es_servicio', e.target.checked)}
                                className="rounded border-gray-300"
                              />
                              Servicio / Mano de obra (usa escudo del negocio si no tiene foto)
                            </label>
                          </td>
                          <td className="px-3 py-2 text-center">
                            <div className="flex flex-col items-center gap-1">
                              {imgSrc ? (
                                <img
                                  src={imgSrc}
                                  alt="Modelo"
                                  className="w-14 h-14 object-contain border rounded bg-white p-0.5"
                                />
                              ) : (
                                <div className="w-14 h-14 border border-dashed rounded bg-gray-50 flex items-center justify-center text-gray-300">
                                  <ImageIcon className="w-5 h-5" />
                                </div>
                              )}
                              <label className="text-[11px] text-indigo-600 hover:underline cursor-pointer inline-flex items-center gap-0.5">
                                <Upload className="w-3 h-3" />
                                {uploadingRowIdx === idx ? '...' : 'Foto'}
                                <input
                                  type="file"
                                  accept="image/png,image/jpeg,image/webp"
                                  onChange={(e) => handleSubirFotoFila(idx, e)}
                                  className="hidden"
                                />
                              </label>
                            </div>
                          </td>
                          <td className="px-2 py-2">
                            <input
                              type="number"
                              step="any"
                              min="0.001"
                              value={ln.cantidad}
                              onChange={(e) => actualizarLinea(idx, 'cantidad', e.target.value)}
                              className="input text-right py-1.5 px-2 text-sm"
                            />
                          </td>
                          <td className="px-2 py-2">
                            <input
                              type="number"
                              step="0.01"
                              min="0"
                              value={ln.precio_unitario}
                              onChange={(e) => actualizarLinea(idx, 'precio_unitario', e.target.value)}
                              className="input text-right py-1.5 px-2 text-sm"
                            />
                          </td>
                          <td className="px-3 py-3 text-right font-semibold text-gray-900">
                            Bs. {sub.toFixed(2)}
                          </td>
                          <td className="px-2 py-2">
                            <div className="flex items-center justify-center gap-1">
                              <button
                                type="button"
                                onClick={() => moverLinea(idx, -1)}
                                disabled={idx === 0}
                                className="p-1 text-gray-400 hover:text-gray-700 disabled:opacity-30"
                                title="Subir"
                              >
                                <ArrowUp className="w-4 h-4" />
                              </button>
                              <button
                                type="button"
                                onClick={() => moverLinea(idx, 1)}
                                disabled={idx === lineas.length - 1}
                                className="p-1 text-gray-400 hover:text-gray-700 disabled:opacity-30"
                                title="Bajar"
                              >
                                <ArrowDown className="w-4 h-4" />
                              </button>
                              <button
                                type="button"
                                onClick={() => eliminarLinea(idx)}
                                className="p-1 text-gray-400 hover:text-red-600"
                                title="Quitar fila"
                              >
                                <Trash2 className="w-4 h-4" />
                              </button>
                            </div>
                          </td>
                        </tr>
                      )
                    })}
                  </tbody>
                </table>
              </div>

              <div className="bg-gray-50 px-4 py-3 border-t flex flex-col sm:flex-row sm:items-center sm:justify-end gap-4">
                <div className="flex items-center gap-2">
                  <span className="text-xs text-gray-600">Descuento global (Bs.):</span>
                  <input
                    type="number"
                    step="0.01"
                    min="0"
                    value={form.descuento}
                    onChange={(e) => setForm({ ...form, descuento: e.target.value })}
                    className="input w-28 text-right py-1 text-sm"
                  />
                </div>
                <div className="text-right">
                  <span className="text-xs font-bold text-gray-600 uppercase mr-2">
                    TOTAL OFERTA Bs.-
                  </span>
                  <span className="text-xl font-extrabold text-indigo-700">
                    {totalOferta.toLocaleString('es-BO', { minimumFractionDigits: 2, maximumFractionDigits: 2 })}
                  </span>
                </div>
              </div>
            </div>

            {/* 3. Condiciones Comerciales, Nota Técnica y Firma */}
            <details className="border rounded-xl p-4 bg-gray-50/60" open>
              <summary className="text-sm font-bold text-gray-800 cursor-pointer">
                Condiciones Comerciales, Nota Técnica y Firma
              </summary>
              <div className="mt-4 space-y-4">
                <div>
                  <label className="block text-xs font-medium text-gray-700 mb-1">
                    Nota técnica al pie de tabla (Nota-.-)
                  </label>
                  <textarea
                    rows={2}
                    value={form.nota_tecnica}
                    onChange={(e) => setForm({ ...form, nota_tecnica: e.target.value })}
                    className="input text-xs"
                  />
                </div>
                <div className="grid grid-cols-1 md:grid-cols-3 gap-3">
                  <div>
                    <label className="block text-xs font-medium text-gray-700 mb-1">Marca</label>
                    <input
                      type="text"
                      value={form.marca}
                      onChange={(e) => setForm({ ...form, marca: e.target.value })}
                      placeholder="Ej: DAHUA"
                      className="input text-sm"
                    />
                  </div>
                  <div>
                    <label className="block text-xs font-medium text-gray-700 mb-1">Garantía de Servicio</label>
                    <input
                      type="text"
                      value={form.garantia_servicio}
                      onChange={(e) => setForm({ ...form, garantia_servicio: e.target.value })}
                      className="input text-sm"
                    />
                  </div>
                  <div>
                    <label className="block text-xs font-medium text-gray-700 mb-1">Tiempo de entrega</label>
                    <input
                      type="text"
                      value={form.tiempo_entrega}
                      onChange={(e) => setForm({ ...form, tiempo_entrega: e.target.value })}
                      className="input text-sm"
                    />
                  </div>
                  <div>
                    <label className="block text-xs font-medium text-gray-700 mb-1">Forma de pago</label>
                    <input
                      type="text"
                      value={form.forma_pago}
                      onChange={(e) => setForm({ ...form, forma_pago: e.target.value })}
                      className="input text-sm"
                    />
                  </div>
                  <div>
                    <label className="block text-xs font-medium text-gray-700 mb-1">Duración de la oferta</label>
                    <input
                      type="text"
                      value={form.duracion_oferta}
                      onChange={(e) => setForm({ ...form, duracion_oferta: e.target.value })}
                      className="input text-sm"
                    />
                  </div>
                  <div>
                    <label className="block text-xs font-medium text-gray-700 mb-1">Lugar de entrega</label>
                    <input
                      type="text"
                      value={form.lugar_entrega}
                      onChange={(e) => setForm({ ...form, lugar_entrega: e.target.value })}
                      className="input text-sm"
                    />
                  </div>
                </div>
                <div className="grid grid-cols-1 md:grid-cols-3 gap-3">
                  <div>
                    <label className="block text-xs font-medium text-gray-700 mb-1">Expresión de precios</label>
                    <input
                      type="text"
                      value={form.moneda_texto}
                      onChange={(e) => setForm({ ...form, moneda_texto: e.target.value })}
                      className="input text-sm"
                    />
                  </div>
                  <div>
                    <label className="block text-xs font-medium text-gray-700 mb-1">Nombre firmante</label>
                    <input
                      type="text"
                      value={form.firmante_nombre}
                      onChange={(e) => setForm({ ...form, firmante_nombre: e.target.value })}
                      className="input text-sm"
                    />
                  </div>
                  <div>
                    <label className="block text-xs font-medium text-gray-700 mb-1">Cargo firmante</label>
                    <input
                      type="text"
                      value={form.firmante_cargo}
                      onChange={(e) => setForm({ ...form, firmante_cargo: e.target.value })}
                      className="input text-sm"
                    />
                  </div>
                </div>
              </div>
            </details>
          </div>
        )}

        {/* Footer Acciones */}
        <div className="px-6 py-4 border-t bg-gray-50 rounded-b-xl flex flex-col sm:flex-row items-center justify-between gap-3">
          <button type="button" onClick={onClose} className="btn btn-secondary w-full sm:w-auto">
            Cancelar
          </button>
          <div className="flex flex-col sm:flex-row gap-3 w-full sm:w-auto">
            <button
              type="button"
              disabled={procesando || loadingInit}
              onClick={() => guardarProforma(false)}
              className="btn btn-secondary flex items-center justify-center gap-2"
            >
              <Save className="w-4 h-4" />
              Solo Guardar
            </button>
            <button
              type="button"
              disabled={procesando || loadingInit}
              onClick={() => guardarProforma(true)}
              className="btn bg-indigo-600 hover:bg-indigo-700 text-white font-semibold px-5 py-2.5 rounded-lg flex items-center justify-center gap-2 shadow-sm"
            >
              <FileDown className="w-5 h-5" />
              {procesando ? 'Generando .ODT...' : 'Guardar y Descargar .ODT (Writer)'}
            </button>
          </div>
        </div>
      </div>
    </div>
  )
}
