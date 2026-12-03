import base64
import json
import numpy as np
from io import BytesIO
from PIL import Image
from django.utils import timezone
from rest_framework.decorators import api_view, permission_classes, throttle_classes
from rest_framework.permissions import IsAuthenticated
from rest_framework.response import Response
from rest_framework import status
from rest_framework.throttling import UserRateThrottle
from core.services import write_audit
from core.models import AuditLog
from biometrics.services import (
    verify_face, check_duplicate, store_face_template,
    issue_liveness_challenge, consume_liveness_challenge,
)
from biometrics.models import FingerprintCredential, LivenessChallenge
from accounts.views import get_client_ip


class BiometricThrottle(UserRateThrottle):
    rate = '10/minute'


def _extract_descriptor(image_b64: str) -> list | None:
    """
    Decode a base64 image and extract a 128-float face descriptor using DeepFace.
    Returns None if no face is detected.
    """
    try:
        from deepface import DeepFace
        img_bytes = base64.b64decode(image_b64)
        img = Image.open(BytesIO(img_bytes)).convert('RGB')
        # Save to temp buffer for DeepFace
        buf = BytesIO()
        img.save(buf, format='JPEG')
        buf.seek(0)
        result = DeepFace.represent(
            img_path=np.array(img),
            model_name='Facenet',
            enforce_detection=True,
        )
        return result[0]['embedding']
    except Exception:
        return None


@api_view(['POST'])
@permission_classes([IsAuthenticated])
@throttle_classes([BiometricThrottle])
def liveness_challenge(request):
    """Issue a liveness challenge for the authenticated user."""
    challenge = issue_liveness_challenge(request.user)
    return Response({
        'challenge_id': str(challenge.id),
        'action': challenge.action,
        'action_label': challenge.get_action_display(),
        'expires_in': 60,
    })


@api_view(['POST'])
@permission_classes([IsAuthenticated])
@throttle_classes([BiometricThrottle])
def enroll_face(request):
    """
    Enroll a face for the authenticated user.
    Expects: { image_b64, challenge_id }
    """
    image_b64 = request.data.get('image_b64', '')
    challenge_id = request.data.get('challenge_id', '')

    # Verify liveness challenge first
    ok, err = consume_liveness_challenge(challenge_id, request.user)
    if not ok:
        write_audit(AuditLog.EventType.LIVENESS_FAILED, actor=request.user,
                    ip_address=get_client_ip(request))
        return Response({'error': err}, status=status.HTTP_400_BAD_REQUEST)

    write_audit(AuditLog.EventType.LIVENESS_PASSED, actor=request.user,
                ip_address=get_client_ip(request))

    descriptor = _extract_descriptor(image_b64)
    if descriptor is None:
        return Response({'error': 'No face detected in image.'},
                        status=status.HTTP_400_BAD_REQUEST)

    # Deduplication check
    if check_duplicate(descriptor, exclude_user=request.user):
        write_audit(AuditLog.EventType.DEDUP_MATCH, actor=request.user,
                    ip_address=get_client_ip(request))
        return Response(
            {'error': 'This face is already registered to another account.'},
            status=status.HTTP_409_CONFLICT,
        )

    store_face_template(request.user, descriptor)
    return Response({'ok': True, 'message': 'Face enrolled successfully.'})


@api_view(['POST'])
@permission_classes([IsAuthenticated])
@throttle_classes([BiometricThrottle])
def verify_face_view(request):
    """
    Verify face for login/voting authentication.
    Expects: { image_b64, challenge_id }
    """
    image_b64 = request.data.get('image_b64', '')
    challenge_id = request.data.get('challenge_id', '')
    ip = get_client_ip(request)

    ok, err = consume_liveness_challenge(challenge_id, request.user)
    if not ok:
        write_audit(AuditLog.EventType.LIVENESS_FAILED, actor=request.user, ip_address=ip)
        return Response({'error': err}, status=status.HTTP_400_BAD_REQUEST)

    write_audit(AuditLog.EventType.LIVENESS_PASSED, actor=request.user, ip_address=ip)

    descriptor = _extract_descriptor(image_b64)
    if descriptor is None:
        return Response({'error': 'No face detected.'}, status=status.HTTP_400_BAD_REQUEST)

    if verify_face(request.user, descriptor):
        write_audit(AuditLog.EventType.LOGIN_SUCCESS, actor=request.user,
                    payload={'method': 'face'}, ip_address=ip)
        return Response({'ok': True, 'verified': True})

    write_audit(AuditLog.EventType.LOGIN_FAILED, actor=request.user,
                payload={'method': 'face'}, ip_address=ip)
    return Response({'ok': True, 'verified': False,
                     'message': 'Face did not match. Please try again.'})


@api_view(['POST'])
@permission_classes([IsAuthenticated])
def webauthn_register_begin(request):
    """Begin WebAuthn registration — returns challenge options for the browser."""
    try:
        import webauthn
        options = webauthn.generate_registration_options(
            rp_id=request.get_host().split(':')[0],
            rp_name='BVS Elections',
            user_id=str(request.user.pk).encode(),
            user_name=request.user.email,
            user_display_name=request.user.full_name,
        )
        request.session['webauthn_register_challenge'] = base64.b64encode(
            options.challenge
        ).decode()
        return Response(json.loads(webauthn.options_to_json(options)))
    except Exception as e:
        return Response({'error': str(e)}, status=status.HTTP_500_INTERNAL_SERVER_ERROR)


@api_view(['POST'])
@permission_classes([IsAuthenticated])
def webauthn_register_complete(request):
    """Complete WebAuthn registration — verify and store the credential."""
    try:
        import webauthn
        challenge_b64 = request.session.get('webauthn_register_challenge')
        if not challenge_b64:
            return Response({'error': 'No registration in progress.'},
                            status=status.HTTP_400_BAD_REQUEST)

        credential = webauthn.verify_registration_response(
            credential=request.data,
            expected_challenge=base64.b64decode(challenge_b64),
            expected_rp_id=request.get_host().split(':')[0],
            expected_origin=f"https://{request.get_host()}",
        )
        FingerprintCredential.objects.create(
            user=request.user,
            credential_id=credential.credential_id,
            public_key=credential.credential_public_key,
            sign_count=credential.sign_count,
            device_name=request.data.get('device_name', ''),
        )
        del request.session['webauthn_register_challenge']
        return Response({'ok': True})
    except Exception as e:
        return Response({'error': str(e)}, status=status.HTTP_400_BAD_REQUEST)


@api_view(['POST'])
@permission_classes([IsAuthenticated])
def webauthn_auth_begin(request):
    """Begin WebAuthn authentication."""
    try:
        import webauthn
        credentials = FingerprintCredential.objects.filter(user=request.user)
        if not credentials.exists():
            return Response({'error': 'No fingerprint registered.'},
                            status=status.HTTP_404_NOT_FOUND)
        options = webauthn.generate_authentication_options(
            rp_id=request.get_host().split(':')[0],
            allow_credentials=[
                webauthn.PublicKeyCredentialDescriptor(id=bytes(c.credential_id))
                for c in credentials
            ],
        )
        request.session['webauthn_auth_challenge'] = base64.b64encode(
            options.challenge
        ).decode()
        return Response(json.loads(webauthn.options_to_json(options)))
    except Exception as e:
        return Response({'error': str(e)}, status=status.HTTP_500_INTERNAL_SERVER_ERROR)


@api_view(['POST'])
@permission_classes([IsAuthenticated])
def webauthn_auth_complete(request):
    """Complete WebAuthn authentication — verify assertion."""
    try:
        import webauthn
        challenge_b64 = request.session.get('webauthn_auth_challenge')
        if not challenge_b64:
            return Response({'error': 'No authentication in progress.'},
                            status=status.HTTP_400_BAD_REQUEST)

        cred_id = base64.b64decode(request.data.get('id', ''))
        credential = FingerprintCredential.objects.get(
            user=request.user, credential_id=cred_id
        )
        webauthn.verify_authentication_response(
            credential=request.data,
            expected_challenge=base64.b64decode(challenge_b64),
            expected_rp_id=request.get_host().split(':')[0],
            expected_origin=f"https://{request.get_host()}",
            credential_public_key=bytes(credential.public_key),
            credential_current_sign_count=credential.sign_count,
        )
        credential.sign_count += 1
        credential.last_used_at = timezone.now()
        credential.save(update_fields=['sign_count', 'last_used_at'])
        del request.session['webauthn_auth_challenge']

        write_audit(AuditLog.EventType.LOGIN_SUCCESS, actor=request.user,
                    payload={'method': 'fingerprint'},
                    ip_address=get_client_ip(request))
        return Response({'ok': True, 'verified': True})
    except Exception as e:
        write_audit(AuditLog.EventType.LOGIN_FAILED, actor=request.user,
                    payload={'method': 'fingerprint', 'error': str(e)},
                    ip_address=get_client_ip(request))
        return Response({'error': str(e)}, status=status.HTTP_400_BAD_REQUEST)
