import { AlertCircle, CalendarClock, Mic, MicOff, MonitorUp, PhoneOff, Video, VideoOff } from 'lucide-react'
import { useEffect, useRef, useState } from 'react'
import { Link, useParams } from 'react-router-dom'
import { useAuth } from '@/context/AuthContext'
import { extractApiErrorMessage, getAccessToken } from '@/services/api/client'
import { phaseDService } from '@/services/assessment/phaseDService'

interface InterviewOption {
  id: string
  interview_type: string
  scheduled_at: string
  duration_minutes: number
  status: string
  candidate_name?: string
  recruiter_name?: string
  meeting_reference?: string
}

function describeMediaError(err: unknown): string {
  if (err && typeof err === 'object' && 'name' in err) {
    const name = String((err as { name: string }).name)
    if (name === 'NotAllowedError' || name === 'PermissionDeniedError') {
      return 'Camera or microphone permission was denied. Allow access in your browser address bar and try again.'
    }
    if (name === 'NotFoundError' || name === 'DevicesNotFoundError') {
      return 'No camera or microphone was detected on this device.'
    }
    if (name === 'NotReadableError' || name === 'TrackStartError') {
      return 'Your camera or microphone is currently in use by another application.'
    }
  }
  return extractApiErrorMessage(err, err instanceof Error ? err.message : 'Unable to initialize camera or video call.')
}

async function acquireLocalMedia(): Promise<MediaStream> {
  if (!navigator.mediaDevices?.getUserMedia) {
    throw new Error('Your browser does not support camera/microphone access on this origin.')
  }
  try {
    return await navigator.mediaDevices.getUserMedia({ video: true, audio: true })
  } catch {
    // Graceful fallback if only camera or only microphone is attached
    try {
      return await navigator.mediaDevices.getUserMedia({ video: true, audio: false })
    } catch {
      return await navigator.mediaDevices.getUserMedia({ video: false, audio: true })
    }
  }
}

export default function InterviewRoom() {
  const { interviewId: routeInterviewId = '' } = useParams<{ interviewId: string }>()
  const { user } = useAuth()
  const isHR = user?.role === 'HR'

  const localVideoRef = useRef<HTMLVideoElement | null>(null)
  const remoteVideoRef = useRef<HTMLVideoElement | null>(null)
  const pcRef = useRef<RTCPeerConnection | null>(null)
  const wsRef = useRef<WebSocket | null>(null)
  const streamRef = useRef<MediaStream | null>(null)

  const [interviews, setInterviews] = useState<InterviewOption[]>([])
  const [selectedInterviewId, setSelectedInterviewId] = useState<string>(routeInterviewId)
  const [loadingInterviews, setLoadingInterviews] = useState<boolean>(!routeInterviewId)

  const [connStatus, setConnStatus] = useState<'idle' | 'preview' | 'connecting' | 'connected' | 'error'>('idle')
  const [peerConnected, setPeerConnected] = useState(false)
  const [camOn, setCamOn] = useState(true)
  const [micOn, setMicOn] = useState(true)
  const [recConsent, setRecConsent] = useState(false)
  const [error, setError] = useState<string | null>(null)
  const [notice, setNotice] = useState<string | null>(null)

  const activeInterviewId = routeInterviewId || selectedInterviewId

  useEffect(() => {
    if (routeInterviewId) {
      setSelectedInterviewId(routeInterviewId)
      setLoadingInterviews(false)
      return
    }
    let active = true
    setLoadingInterviews(true)
    phaseDService
      .listInterviews()
      .then((rows: InterviewOption[]) => {
        if (!active) return
        const available = (rows ?? []).filter((iv) => iv.status !== 'cancelled')
        setInterviews(available)
        if (available.length > 0) {
          setSelectedInterviewId(available[0].id)
        }
      })
      .catch(() => {
        if (active) setInterviews([])
      })
      .finally(() => {
        if (active) setLoadingInterviews(false)
      })
    return () => {
      active = false
    }
  }, [routeInterviewId])

  const cleanup = () => {
    wsRef.current?.close()
    pcRef.current?.close()
    streamRef.current?.getTracks().forEach((t) => t.stop())
    wsRef.current = null
    pcRef.current = null
    streamRef.current = null
    if (localVideoRef.current) localVideoRef.current.srcObject = null
    if (remoteVideoRef.current) remoteVideoRef.current.srcObject = null
    setPeerConnected(false)
    setConnStatus('idle')
  }

  useEffect(() => cleanup, [])

  const startLocalPreview = async () => {
    setError(null)
    setNotice(null)
    try {
      const media = streamRef.current ?? (await acquireLocalMedia())
      streamRef.current = media
      if (localVideoRef.current) localVideoRef.current.srcObject = media
      setCamOn(media.getVideoTracks().some((t) => t.enabled))
      setMicOn(media.getAudioTracks().some((t) => t.enabled))
      setConnStatus('preview')
      setNotice('Camera and microphone preview active. Select a scheduled interview to start a live call.')
    } catch (err) {
      setConnStatus('error')
      setError(describeMediaError(err))
    }
  }

  const joinRoom = async () => {
    setError(null)
    setNotice(null)
    if (!activeInterviewId) {
      setError('No scheduled interview selected. Schedule an interview first or use "Preview Camera" to test your setup.')
      return
    }

    setConnStatus('connecting')
    try {
      const joinInfo = await phaseDService.joinInterview(activeInterviewId)
      const token = getAccessToken()
      if (!token) {
        throw new Error('Your session token is unavailable. Please sign in again.')
      }

      const media = streamRef.current ?? (await acquireLocalMedia())
      streamRef.current = media
      if (localVideoRef.current) localVideoRef.current.srcObject = media
      setCamOn(media.getVideoTracks().some((t) => t.enabled))
      setMicOn(media.getAudioTracks().some((t) => t.enabled))

      const pc = new RTCPeerConnection({ iceServers: joinInfo.ice_servers })
      pcRef.current = pc
      media.getTracks().forEach((track) => pc.addTrack(track, media))

      pc.ontrack = (evt) => {
        if (remoteVideoRef.current) remoteVideoRef.current.srcObject = evt.streams[0]
        setPeerConnected(true)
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

      ws.onopen = () => {
        setConnStatus('connected')
        setNotice(`Connected to room ${joinInfo.meeting_reference}. Waiting for the other participant to join.`)
      }
      ws.onmessage = async (event) => {
        const msg = JSON.parse(event.data)
        if (msg.type === 'peer_joined') {
          setPeerConnected(true)
          const offer = await pc.createOffer()
          await pc.setLocalDescription(offer)
          ws.send(JSON.stringify({ type: 'offer', sdp: offer }))
        } else if (msg.type === 'offer') {
          setPeerConnected(true)
          await pc.setRemoteDescription(new RTCSessionDescription(msg.sdp))
          const answer = await pc.createAnswer()
          await pc.setLocalDescription(answer)
          ws.send(JSON.stringify({ type: 'answer', sdp: answer }))
        } else if (msg.type === 'answer') {
          await pc.setRemoteDescription(new RTCSessionDescription(msg.sdp))
        } else if (msg.type === 'ice' && msg.candidate) {
          await pc.addIceCandidate(new RTCIceCandidate(msg.candidate))
        } else if (msg.type === 'peer_left') {
          setPeerConnected(false)
          if (remoteVideoRef.current) remoteVideoRef.current.srcObject = null
        }
      }
      ws.onerror = () => setError('WebSocket signaling interrupted. Verify both participants are online.')
      ws.onclose = () => {
        setPeerConnected(false)
      }
    } catch (err) {
      setConnStatus('error')
      setError(describeMediaError(err))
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
    try {
      const display = await navigator.mediaDevices.getDisplayMedia({ video: true })
      const screenTrack = display.getVideoTracks()[0]
      const sender = pcRef.current.getSenders().find((s) => s.track?.kind === 'video')
      if (sender) await sender.replaceTrack(screenTrack)
      screenTrack.onended = () => {
        const camTrack = streamRef.current?.getVideoTracks()[0]
        if (camTrack && sender) sender.replaceTrack(camTrack)
      }
    } catch (err) {
      setError(describeMediaError(err))
    }
  }
  const toggleConsent = async () => {
    const next = !recConsent
    setRecConsent(next)
    if (!activeInterviewId) return
    try {
      await phaseDService.submitConsent(activeInterviewId, next, true)
    } catch (err) {
      setError(extractApiErrorMessage(err, 'Could not save recording consent.'))
    }
  }

  const isActiveCall = connStatus === 'connecting' || connStatus === 'connected'
  const isMediaOn = isActiveCall || connStatus === 'preview'

  return (
    <div className="animate-fade-in space-y-5">
      <div className="flex flex-wrap items-center justify-between gap-3">
        <div>
          <p className="text-xs font-semibold uppercase tracking-[0.16em] text-teal">
            Live WebRTC Interview Room
          </p>
          <h1 className="font-display text-3xl font-semibold text-espresso">Interview Session</h1>
        </div>
        <span
          className={`rounded-full px-3.5 py-1 text-xs font-semibold capitalize ${
            connStatus === 'connected'
              ? 'bg-teal/15 text-teal'
              : connStatus === 'error'
                ? 'bg-danger/10 text-danger'
                : 'bg-ivory text-espresso'
          }`}
        >
          Status: {connStatus}
        </span>
      </div>

      {/* Session selector when opened directly from sidebar (/hr/interview-room or /student/interview-room) */}
      {!routeInterviewId && (
        <div className="editorial-card flex flex-wrap items-center justify-between gap-3 rounded-2xl p-4">
          {loadingInterviews ? (
            <p className="text-xs text-muted">Loading scheduled interviews…</p>
          ) : interviews.length > 0 ? (
            <div className="flex flex-wrap items-center gap-3">
              <label htmlFor="interview-select" className="text-xs font-semibold text-espresso">
                Select Scheduled Interview:
              </label>
              <select
                id="interview-select"
                value={selectedInterviewId}
                onChange={(e) => setSelectedInterviewId(e.target.value)}
                className="rounded-full border border-border bg-cream px-4 py-1.5 text-xs font-medium text-espresso"
              >
                {interviews.map((iv) => (
                  <option key={iv.id} value={iv.id}>
                    {iv.interview_type} · {new Date(iv.scheduled_at).toLocaleString()} ({iv.status})
                  </option>
                ))}
              </select>
            </div>
          ) : (
            <div className="flex flex-wrap items-center gap-2 text-xs text-muted">
              <CalendarClock className="h-4 w-4 text-terracotta" />
              <span>
                No scheduled interviews yet. You can preview your camera below, or{' '}
                <Link
                  to={isHR ? '/hr/interviews' : '/student/interviews'}
                  className="font-semibold text-teal underline underline-offset-2"
                >
                  {isHR ? 'schedule an interview' : 'view interview invitations'}
                </Link>{' '}
                to start a live call.
              </span>
            </div>
          )}
        </div>
      )}

      {error && (
        <div role="alert" className="flex items-start gap-2 rounded-2xl border border-danger/30 bg-danger/5 px-4 py-3 text-sm text-danger">
          <AlertCircle className="mt-0.5 h-4 w-4 shrink-0" />
          <span>{error}</span>
        </div>
      )}
      {notice && !error && (
        <p role="status" className="rounded-2xl border border-teal/25 bg-teal/5 px-4 py-2.5 text-xs text-teal">
          {notice}
        </p>
      )}

      <div className="grid gap-4 md:grid-cols-2">
        <div className="editorial-card overflow-hidden rounded-3xl p-3">
          <p className="mb-2 text-xs font-semibold text-muted">Your Camera</p>
          <div className="relative">
            <video
              ref={localVideoRef}
              autoPlay
              muted
              playsInline
              className="aspect-video w-full rounded-2xl bg-espresso/90 object-cover"
            />
            {!isMediaOn && (
              <div className="pointer-events-none absolute inset-0 flex flex-col items-center justify-center rounded-2xl text-cream/75">
                <VideoOff className="h-7 w-7" />
                <p className="mt-2 text-xs">Camera off — click Preview or Join Call</p>
              </div>
            )}
          </div>
        </div>

        <div className="editorial-card overflow-hidden rounded-3xl p-3">
          <p className="mb-2 text-xs font-semibold text-muted">Remote Participant</p>
          <div className="relative">
            <video
              ref={remoteVideoRef}
              autoPlay
              playsInline
              className="aspect-video w-full rounded-2xl bg-espresso/90 object-cover"
            />
            {!peerConnected && (
              <div className="pointer-events-none absolute inset-0 flex flex-col items-center justify-center rounded-2xl text-cream/75">
                <Video className="h-7 w-7" />
                <p className="mt-2 text-xs">
                  {connStatus === 'connected'
                    ? 'Waiting for the other participant to join…'
                    : 'Not connected to a call yet'}
                </p>
              </div>
            )}
          </div>
        </div>
      </div>

      <div className="editorial-panel flex flex-wrap items-center justify-between gap-4 rounded-3xl p-5">
        <label className="inline-flex cursor-pointer items-center gap-2 text-xs text-espresso">
          <input
            type="checkbox"
            checked={recConsent}
            onChange={toggleConsent}
            className="h-4 w-4 accent-teal"
          />
          I consent to interview recording (both participants must consent)
        </label>

        <div className="flex flex-wrap items-center gap-2">
          {!isActiveCall && (
            <>
              <button
                type="button"
                onClick={startLocalPreview}
                className="cursor-pointer rounded-full border border-border bg-cream px-4 py-2 text-xs font-semibold text-espresso hover:bg-beige/60"
              >
                {connStatus === 'preview' ? 'Camera Ready' : 'Preview Camera'}
              </button>
              <button
                type="button"
                onClick={joinRoom}
                disabled={!activeInterviewId}
                className="cursor-pointer rounded-full bg-teal px-5 py-2 text-xs font-semibold text-cream transition hover:bg-teal-dark disabled:cursor-not-allowed disabled:opacity-50"
              >
                Join Video Call
              </button>
            </>
          )}

          {isMediaOn && (
            <>
              <button
                type="button"
                aria-label={camOn ? 'Turn off camera' : 'Turn on camera'}
                onClick={toggleCam}
                className="cursor-pointer rounded-full border border-border bg-cream p-2.5 text-espresso"
              >
                {camOn ? <Video className="h-4 w-4" /> : <VideoOff className="h-4 w-4 text-danger" />}
              </button>
              <button
                type="button"
                aria-label={micOn ? 'Mute microphone' : 'Unmute microphone'}
                onClick={toggleMic}
                className="cursor-pointer rounded-full border border-border bg-cream p-2.5 text-espresso"
              >
                {micOn ? <Mic className="h-4 w-4" /> : <MicOff className="h-4 w-4 text-danger" />}
              </button>
              {isActiveCall && (
                <button
                  type="button"
                  aria-label="Share screen"
                  onClick={shareScreen}
                  className="cursor-pointer rounded-full border border-border bg-cream p-2.5 text-espresso"
                >
                  <MonitorUp className="h-4 w-4" />
                </button>
              )}
              <button
                type="button"
                aria-label="Leave call"
                onClick={cleanup}
                className="cursor-pointer rounded-full bg-danger p-2.5 text-cream"
              >
                <PhoneOff className="h-4 w-4" />
              </button>
            </>
          )}
        </div>
      </div>
    </div>
  )
}
