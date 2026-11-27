// HTTP doubles verify UI behavior only. PostgreSQL/FastAPI persistence has separate real-service coverage.
import { fireEvent, render, screen } from '@testing-library/react'
import { MemoryRouter } from 'react-router-dom'
import { expect, it, vi } from 'vitest'
import PriorityScore from '../src/PriorityScore'
import NormalizedResult from '../src/NormalizedResult'
import AnalysisLookup from '../src/AnalysisLookup'
import ContentDetail from '../src/ContentDetail'

const message = 'Este puntaje ayuda a ordenar la atención de revisión periodística. No representa una probabilidad o porcentaje de falsedad ni certeza factual. Requiere revisión humana.'
const record = { analysis_id:'case15',content_id:'content15',created_by:'owner',raw_text:'TEXTO FICTICIO HU-15',created_at:'2026-11-05T14:00:00Z',analysis_code:'AN-000000000015',analysis_created_at:'2026-11-05T14:00:00Z',analysis_status:'PERSISTED',request_status:'PERSISTED',normalization_status:'VALID',priority_available:true,priority_level:'HIGH',priority_label:'Alta',priority_message:'Prioridad recomendada para revisión humana.',priority_provider_mode:'CONTROLLED_PROVIDER_TEST',score_available:true,priority_score:75,score_message:message,indicators:[],explanation:'Ejemplo controlado',provider_mode:'CONTROLLED_PROVIDER_TEST' }
const response = (value:unknown,status=200) => ({ok:status<400,status,json:async()=>value})

it.each([0,1,75,99,100])('HU-15: muestra exactamente %i de 100 con nombre accesible y significado correcto', score => {
  render(<PriorityScore value={{score_available:true,priority_score:score,score_message:message}} />)
  expect(screen.getAllByTestId('priority-score')).toHaveLength(1)
  expect(screen.getByTestId('priority-score')).toHaveTextContent(`${score} de 100`)
  expect(screen.getByTestId('priority-score')).toHaveAccessibleName('Puntaje de priorización')
  expect(screen.getByTestId('priority-score')).not.toHaveTextContent('%')
  expect(screen.getByText(message)).toBeInTheDocument()
  expect(screen.getByText(/Escala de 0 a 100/)).toBeInTheDocument()
})

it.each([undefined,null,-1,101,1.5,'75',true,NaN,Infinity])('HU-15: dato de presentación no válido %s nunca se corrige ni recibe un default', score => {
  // Deliberately malformed runtime response exercises defensive rendering, not production normalization.
  render(<PriorityScore value={{score_available:true,priority_score:score as number}} />)
  expect(screen.queryByTestId('priority-score')).not.toBeInTheDocument()
  expect(screen.getByText(/no equivale a cero/)).toBeInTheDocument()
})

it('HU-15: un score en una respuesta inhabilitada no es un resultado válido', () => {
  render(<PriorityScore value={{score_available:false,priority_score:75}} />)
  expect(screen.queryByTestId('priority-score')).not.toBeInTheDocument()
  expect(screen.getByRole('status')).toHaveTextContent('Sin puntaje validado disponible')
})

it.each([['HIGH','Alta',0],['LOW','Baja',100]])('HU-15: Resultado conserva %s, etiqueta %s y puntaje %i sin recalcular ni invocar al proveedor', async (level,label,score) => {
  const fetcher=vi.fn().mockResolvedValue(response({...record,priority_level:level,priority_label:label,priority_score:score}))
  vi.stubGlobal('fetch',fetcher)
  render(<MemoryRouter><NormalizedResult analysisId="case15" /></MemoryRouter>)
  expect(await screen.findByTestId('priority-score')).toHaveTextContent(`${score} de 100`)
  expect(screen.getByTestId('recommended-priority')).toHaveTextContent(label as string)
  fireEvent.click(screen.getByText('Inspeccionar campos técnicos de HU-13'))
  expect(screen.getByTestId('normalized-document')).toHaveTextContent(`"priority_score": ${score}`)
  expect(fetcher).toHaveBeenCalledTimes(1)
  expect(fetcher.mock.calls[0][0]).toContain('/normalized-result')
  expect(fetcher.mock.calls[0][1]).toMatchObject({credentials:'include',cache:'no-store'})
})

it.each(['PENDING','REQUESTED','RUNNING','RESPONSE_RECEIVED','INVALID','ERROR','FAILED','INTERRUPTED'])('HU-15: %s no recibe puntaje numérico final', async status => {
  const fetcher=vi.fn().mockResolvedValueOnce(response({},409)).mockResolvedValue(response({...record,normalization_status:status,priority_available:false,priority_level:null,priority_label:null,score_available:false,priority_score:null,score_message:'Puntaje no disponible. La ausencia no equivale a cero.'}))
  vi.stubGlobal('fetch',fetcher)
  render(<MemoryRouter><NormalizedResult analysisId="case15" /></MemoryRouter>)
  expect(await screen.findByText('Estado de normalización: '+status)).toBeInTheDocument()
  expect(screen.queryByTestId('priority-score')).not.toBeInTheDocument()
  expect(screen.queryByTestId('normalized-document')).not.toBeInTheDocument()
  expect(screen.getByTestId('analysis-code')).toHaveTextContent(record.analysis_code)
  expect(fetcher.mock.calls.every(([,init])=>!init.method||init.method==='GET')).toBe(true)
})

it('HU-15: Bandeja recupera score cero desde la consulta exacta, sin inferirlo', async () => {
  const fetcher=vi.fn().mockResolvedValue(response({...record,priority_score:0}))
  vi.stubGlobal('fetch',fetcher)
  render(<MemoryRouter initialEntries={['/bandeja?codigo='+record.analysis_code]}><AnalysisLookup /></MemoryRouter>)
  expect(await screen.findByTestId('priority-score')).toHaveTextContent('0 de 100')
  expect(screen.getByRole('table')).toHaveAccessibleName('Resultado de consulta individual por código')
  expect(fetcher).toHaveBeenCalledTimes(1)
})

it('HU-15: detalle muestra el mismo score y conserva identidad/contenido', async () => {
  const fetcher=vi.fn()
    .mockResolvedValueOnce(response(record))
    .mockResolvedValueOnce(response({ items: [] }))
    .mockResolvedValueOnce(response({ items: [] }));vi.stubGlobal('fetch',fetcher)
  render(<MemoryRouter><ContentDetail contentId="content15" /></MemoryRouter>)
  expect(await screen.findByTestId('priority-score')).toHaveTextContent('75 de 100')
  expect(screen.getByTestId('analysis-code')).toHaveTextContent(record.analysis_code)
  expect(screen.getByTestId('registered-text')).toHaveTextContent(record.raw_text)
  expect(fetcher.mock.calls.map(([, init]) => init?.method ?? 'GET')).toEqual(['GET', 'GET', 'GET', 'GET', 'GET'])
})
