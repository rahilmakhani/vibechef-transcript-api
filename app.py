from flask import Flask, request, jsonify
from youtube_transcript_api import YouTubeTranscriptApi
from youtube_transcript_api._transcripts import TranscriptsDisabled, NoTranscriptFound
import re

app = Flask(__name__)

def extract_video_id(url):
    patterns = [
        r'youtube\.com/watch\?v=([^&]+)',
        r'youtu\.be/([^?]+)',
        r'youtube\.com/shorts/([^?]+)',
        r'youtube\.com/embed/([^?]+)',
    ]
    for pattern in patterns:
        match = re.search(pattern, url)
        if match:
            return match.group(1)
    return None

@app.route('/transcript', methods=['POST'])
def get_transcript():
    try:
        data = request.get_json()
        url = data.get('url', '')

        if not url:
            return jsonify({
                'success': False,
                'error': 'URL is required'
            }), 400

        video_id = extract_video_id(url)

        if not video_id:
            return jsonify({
                'success': False,
                'error': 'Invalid YouTube URL'
            }), 400

        print(f'Fetching transcript for: {video_id}')

        # New API usage
        ytt_api = YouTubeTranscriptApi()

        try:
            fetched = ytt_api.fetch(
                video_id,
                languages=['en', 'en-US', 'en-GB', 'hi']
            )
        except Exception:
            # Try without language filter
            fetched = ytt_api.fetch(video_id)

        # Convert to plain text
        transcript = ' '.join([
            snippet.text for snippet in fetched
        ])

        # Clean up
        transcript = re.sub(r'\[.*?\]', '', transcript)
        transcript = re.sub(r'\s+', ' ', transcript)
        transcript = transcript.strip()

        print(f'Transcript length: {len(transcript)}')

        return jsonify({
            'success': True,
            'transcript': transcript,
            'length': len(transcript)
        })

    except TranscriptsDisabled:
        return jsonify({
            'success': False,
            'error': 'Captions are disabled for this video.'
        }), 404

    except NoTranscriptFound:
        return jsonify({
            'success': False,
            'error': 'No transcript found for this video.'
        }), 404

    except Exception as e:
        print(f'Error: {str(e)}')
        return jsonify({
            'success': False,
            'error': str(e)
        }), 500

@app.route('/health', methods=['GET'])
def health():
    return jsonify({
        'status': 'ok',
        'service': 'vibechef-transcript-api'
    })

if __name__ == '__main__':
    app.run(host='0.0.0.0', port=5000)
