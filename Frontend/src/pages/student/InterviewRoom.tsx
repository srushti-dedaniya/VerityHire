import { Mic, MicOff, MonitorUp, PhoneOff, Video, VideoOff } from 'lucide-react'
import { useEffect, useRef, useState } from 'react'
import { useParams } from 'react-router-dom'
import { getAccessToken } from '@/services/api/client'
import { phaseDService } from '@/services/assessment/phaseDService'

export default function InterviewRoom() {
  const { interviewId = '' } = useParams<{ interviewId: string }>()
  const localVideoRef = useRef<HTMLVideoElement | null>(null)
  const remoteVideoRef = useRef<HTMLVideoElement | null>(null)
  const pcRef = useRef<RTCPeerConnection | null>(null)
  const wsRef = useRef<WebSocket | null>(null)
  const streamRef = useRef<MediaStream | null>(null)

  const [connStatus, setConnStatus] = useState<'idle' | 'connecting' | 'connected' | 'error'>('idle')
  const [camOn, setCamOn] = useState(true)
  const [micOn, setMicOn] = useState(true)
  const [recConsent, setRecConsent] = useState(false)
  const [error, setError] = useState<string | null>(null)

  const cleanup = () => {
    wsRef.current?.close()
    pcRef.current?.close()
    streamRef.current?.getTracks().forEach((t) => t.stop())
    wsRef.current = null
    pcRef.current = null
    streamRef.current = null
    setConnStatus('idle')
  }

  useEffect(() => cleanup, [])

  const joinRoom = async () => {
    setError(null)
    setConnStatus('connecting')
    try {
      const joinInfo = await phaseDService.joinInterview(interviewId)
      const token = getAccessToken()
      if (!token) throw new Error('Authentication token unavailable.')

      const media = await navigator.mediaDevices.getUserMedia({ video: true, audio: true })
      streamRef.current = media
      if (localVideoRef.current) localVideoRef.current.srcObject = media

      const pc = new RTCPeerConnection({ iceServers: joinInfo.ice_servers })
      pcRef.current = pc
      media.getTracks().forEach((track) => pc.addTrack(track, media))

      pc.ontrack = (evt) => {
        if (remoteVideoRef.current) remoteVideoRef.current.srcObject = evt.streams[0]
      }

      const wsProto = window.location.protocol === 'https:' ? 'wss' : 'ws'
      const ws = new WebSocket(
        `${wsProto}://${window.location.host}${joinInfo.signaling_path}?token=${encodeURIComponent(token)}`,
      )
      wsRef.current = ws

      pc.onicecandidate = (evt) => {
        if (evt.candidate && ws.readyState === WebSocket.OPEN) {
          ws.send(JSON.stringify({ type: 'ice', candidate: evt.candidate }))
        }
      }

      ws.onopen = () => setConnStatus('connected')
      ws.onmessage = async (event) => {
        const msg = JSON.parse(event.data)
        if (msg.type === 'peer_joined') {
          const offer = await pc.createOffer()
          await pc.setLocalDescription(offer)
          ws.send(JSON.stringify({ type: 'offer', sdp: offer }))
        } else if (msg.type === 'offer') {
          await pc.setRemoteDescription(new RTCSessionDescription(msg.sdp))
          const answer = await pc.createAnswer()
          await pc.setLocalDescription(answer)
          ws.send(JSON.stringify({ type: 'answer', sdp: answer }))
        } else if (msg.type === 'answer') {
          await pc.setRemoteDescription(new RTCSessionDescription(msg.sdp))
        } else if (msg.type === 'ice' && msg.candidate) {
          await pc.addIceCandidate(new RTCIceCandidate(msg.candidate))
        }
      }
      ws.onerror = () => setError('WebSocket signaling interrupted.')
    } catch (err) {
      setConnStatus('error')
      setError(err instanceof Error ? err.message : 'Unable to initialize camera/WebRTC room.')
    }
  }

  const toggleCam = () => {
    const next = !camOn
    streamRef.current?.getVideoTracks().forEach((t) => (t.enabled = next))
    setCamOn(next)
  }
  const toggleMic = () => {
    const next = !micOn
    streamRef.current?.getAudioTracks().forEach((t) => (t.enabled = next))
    setMicOn(next)
  }
  const shareScreen = async () => {
    if (!pcRef.current) return
    const display = await navigator.mediaDevices.getDisplayMedia({ video: true })
    const screenTrack = display.getVideoTracks()[0]
    const sender = pcRef.current.getSenders().find((s) => s.track?.kind === 'video')
    if (sender) await sender.replaceTrack(screenTrack)
  }
  const toggleConsent = async () => {
    const next = !recConsent
    setRecConsent(next)
    await phaseDService.submitConsent(interviewId, next, true).catch(() => {})
  }

  return (
    <div className="animate-fade-in space-y-5">
      <div className="flex flex-wrap items-center justify-between gap-3">
        <div>
          <p className="text-xs font-semibold uppercase tracking-[0.16em] text-teal">
            Live WebRTC Interview Room
          </p>
          <h1 className="font-display text-3xl font-semibold text-espresso">Interview Session</h1>
        </div>
        <span className="rounded-full bg-ivory px-3.5 py-1 text-xs font-semibold capitalize text-espresso">
          Status: {connStatus}
        </span>
      </div>

      {error && <p className="rounded-2xl bg-danger/10 px-4 py-2 text-sm text-danger">{error}</p>}

      <div className="grid gap-4 md:grid-cols-2">
        <div className="editorial-card overflow-hidden rounded-3xl p-3">
          <p className="mb-2 text-xs font-semibold text-muted">Your Camera</p>
          <video ref={localVideoRef} autoPlay muted playsInline className="aspect-video w-full rounded-2xl bg-espresso/90 object-cover" />
        </div>
        <div className="editorial-card overflow-hidden rounded-3xl p-3">
          <p className="mb-2 text-xs font-semibold text-muted">Remote Participant</p>
          <video ref={remoteVideoRef} autoPlay playsInline className="aspect-video w-full rounded-2xl bg-espresso/90 object-cover" />
        </div>
      </div>

      <div className="editorial-panel flex flex-wrap items-center justify-between gap-4 rounded-3xl p-5">
        <label className="inline-flex cursor-pointer items-center gap-2 text-xs text-espresso">
          <input type="checkbox" checked={recConsent} onChange={toggleConsent} className="h-4 w-4 accent-teal" />
          I consent to interview recording (both participants must consent)
        </label>

        <div className="flex flex-wrap items-center gap-2">
          {connStatus === 'idle' || connStatus === 'error' ? (
            <button type="button" onClick={joinRoom} className="cursor-pointer rounded-full bg-teal px-5 py-2 text-xs font-semibold text-cream">
              Join Video Call
            </button>
          ) : (
            <>
              <button type="button" onClick={toggleCam} className="cursor-pointer rounded-full border border-border bg-cream p-2.5 text-espresso">
                {camOn ? <Video className="h-4 w-4" /> : <VideoOff className="h-4 w-4 text-danger" />}
              </button>
              <button type="button" onClick={toggleMic} className="cursor-pointer rounded-full border border-border bg-cream p-2.5 text-espresso">
                {micOn ? <Mic className="h-4 w-4" /> : <MicOff className="h-4 w-4 text-danger" />}
              </button>
              <button type="button" onClick={shareScreen} className="cursor-pointer rounded-full border border-border bg-cream p-2.5 text-espresso">
                <MonitorUp className="h-4 w-4" />
              </button>
              <button type="button" onClick={cleanup} className="cursor-pointer rounded-full bg-danger p-2.5 text-cream">
                <PhoneOff className="h-4 w-4" />
              </button>
            </>
          )}
        </div>
      </div>
    </div>
  )
}
