from flask import Flask, request, jsonify
from youtube_transcript_api import YouTubeTranscriptApi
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
        
        # Try English first then any language
        try:
            transcript_list = \
                YouTubeTranscriptApi.get_transcript(
                    video_id,
                    languages=['en', 'en-US', 'en-GB']
                )
        except Exception:
            # Try any available language
            transcript_list = \
                YouTubeTranscriptApi.get_transcript(
                    video_id
                )
        
        # Join all text
        transcript = ' '.join([
            item['text']
            for item in transcript_list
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
        
    except Exception as e:
        print(f'Error: {str(e)}')
        
        error_msg = str(e)
        
        if 'No transcripts' in error_msg:
            return jsonify({
                'success': False,
                'error': 'This video has no captions. '
                         'Please try another video.'
            }), 404
            
        if 'disabled' in error_msg:
            return jsonify({
                'success': False,
                'error': 'Captions are disabled '
                         'for this video.'
            }), 404
        
        return jsonify({
            'success': False,
            'error': error_msg
        }), 500

@app.route('/health', methods=['GET'])
def health():
    return jsonify({
        'status': 'ok',
        'service': 'vibechef-transcript-api'
    })

if __name__ == '__main__':
    app.run(host='0.0.0.0', port=5000)
