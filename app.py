from flask import Flask, request, Response
import requests
import os

app = Flask(__name__)

@app.route('/')
def home():
    return {
        'status': 'running',
        'type': 'HTTP Proxy Server',
        'auth': 'No authentication required',
        'usage': 'Set as proxy in yt-dlp'
    }

@app.route('/<path:url>', methods=['GET', 'POST', 'PUT', 'DELETE', 'PATCH', 'HEAD', 'OPTIONS'])
def proxy(url):
    """全てのHTTPメソッドをプロキシ"""
    
    # 完全なURLを構築
    if not url.startswith(('http://', 'https://')):
        # クエリパラメータから実際のURLを取得
        target_url = request.args.get('url')
        if not target_url:
            return {'error': 'Target URL required'}, 400
    else:
        target_url = url
    
    # リクエストヘッダーをコピー（Hostヘッダーは除外）
    headers = {k: v for k, v in request.headers if k.lower() not in ['host', 'proxy-authorization']}
    
    try:
        # リクエストを転送
        resp = requests.request(
            method=request.method,
            url=target_url,
            headers=headers,
            data=request.get_data(),
            params=request.args,
            allow_redirects=False,
            stream=True,
            timeout=30
        )
        
        # レスポンスヘッダーをコピー
        excluded_headers = ['content-encoding', 'content-length', 'transfer-encoding', 'connection']
        response_headers = [(k, v) for k, v in resp.raw.headers.items() if k.lower() not in excluded_headers]
        
        # レスポンスを返す
        return Response(
            resp.content,
            status=resp.status_code,
            headers=response_headers
        )
        
    except requests.exceptions.Timeout:
        return {'error': 'Request timeout'}, 504
    except requests.exceptions.RequestException as e:
        return {'error': f'Proxy error: {str(e)}'}, 502

@app.route('/proxy', methods=['GET', 'POST'])
def proxy_endpoint():
    """専用プロキシエンドポイント（URLをクエリパラメータで受け取る）"""
    target_url = request.args.get('url')
    
    if not target_url:
        return {'error': 'URL parameter required'}, 400
    
    # リクエストヘッダーをコピー
    headers = {k: v for k, v in request.headers if k.lower() not in ['host', 'proxy-authorization']}
    
    try:
        resp = requests.request(
            method=request.method,
            url=target_url,
            headers=headers,
            data=request.get_data(),
            allow_redirects=True,
            stream=True,
            timeout=30
        )
        
        excluded_headers = ['content-encoding', 'content-length', 'transfer-encoding', 'connection']
        response_headers = [(k, v) for k, v in resp.raw.headers.items() if k.lower() not in excluded_headers]
        
        return Response(
            resp.content,
            status=resp.status_code,
            headers=response_headers
        )
        
    except Exception as e:
        return {'error': str(e)}, 502

@app.route('/health')
def health():
    return {'status': 'healthy'}, 200

if __name__ == '__main__':
    port = int(os.environ.get('PORT', 10000))
    app.run(host='0.0.0.0', port=port, debug=False)
