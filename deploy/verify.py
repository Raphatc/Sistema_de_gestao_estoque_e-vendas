"""Read-only smoke by default; --crud uses disposable records on an empty store."""
import base64
import json
import pathlib
import sys
import urllib.error
import urllib.request
import uuid
import datetime
import re

base = sys.argv[1].rstrip('/')
config = dict(line.split('=', 1) for line in pathlib.Path(sys.argv[2]).read_text().splitlines() if '=' in line)
token = base64.b64encode((config['APP_USER_1_USERNAME'] + ':' + config['APP_USER_1_PASSWORD']).encode()).decode()

def request(path, authenticated=False, method='GET', payload=None):
    headers = {'Origin': base, 'User-Agent': 'GreenTab-Deployment-Smoke/1.0'}
    if authenticated:
        headers['Authorization'] = 'Basic ' + token
    data = None
    if payload is not None:
        headers['Content-Type'] = 'application/json'
        data = json.dumps(payload).encode()
    try:
        with urllib.request.urlopen(urllib.request.Request(base + path, data=data, headers=headers, method=method), timeout=20) as response:
            return response.status, response.read()
    except urllib.error.HTTPError as error:
        return error.code, error.read()

status, _ = request('/api/pods')
assert status == 401, ('unauthenticated API', status)
print('Unauthenticated API: 401')
for path in ['/api/pods', '/api/pods/vendas', '/api/caixa']:
    status, content = request(path, True)
    assert status == 200, (path, status)
    result = json.loads(content)
    print(path, '200', ('rows=' + str(len(result))) if isinstance(result, list) else 'JSON object')
status, html = request('/')
assert status == 200 and b'/_next/static/' in html and b'Iniciando' in html, ('original frontend bootstrap', status)
print('Original frontend: 200')
assets = set(re.findall(r'(?:href|src)="(/_next/static/[^"?]+\.(?:css|js))', html.decode()))
assert any(path.endswith('.css') for path in assets), 'No stylesheet referenced by frontend.'
for path in sorted(assets):
    status, content = request(path)
    assert status == 200 and len(content) > 0, ('static asset inaccessible', path, status)
    if path.endswith('.css'):
        assert b'<!DOCTYPE' not in content and b'@import "tailwindcss"' not in content, 'Stylesheet was not compiled.'
print('Referenced CSS and JavaScript: 200')

if '--crud' in sys.argv:
    def call(path, method='GET', payload=None, expected=200):
        status, content = request(path, True, method, payload)
        assert status == expected, (path, method, status)
        return json.loads(content) if content and content[:1] in (b'{', b'[') else None

    assert call('/api/pods') == [] and call('/api/pods/vendas') == [], 'CRUD smoke requires an empty, isolated deployment.'
    initial_cash = call('/api/caixa')
    assert all(initial_cash[key] == 0 for key in ('saldo', 'divida', 'gastoMercadoria')), 'CRUD smoke requires zero initial cash.'
    marker = 'DEPLOY_TEST_' + uuid.uuid4().hex
    product = call('/api/pods', 'POST', {'marca': marker, 'sabor': marker, 'estoque': 2,
                                      'precoAtacado': 10, 'precoVarejo': 20})
    product_path = '/api/pods/' + str(product['id'])
    try:
        product = call(product_path + '/precos?atacado=11&varejo=25', 'PUT')
        assert product['precoVarejo'] == 25
        assert call(product_path + '/ajustar-estoque?quantidade=3', 'PUT')['estoque'] == 3
        assert call(product_path + '/vender', 'PUT')['estoque'] == 2
        assert len(call('/api/pods/vendas')) == 1
        assert call('/api/caixa') != initial_cash
        assert call(product_path + '/desfazer-venda', 'PUT')['estoque'] == 3
        assert call('/api/pods/vendas') == [] and call('/api/caixa') == initial_cash
        for debt in (10, 100):
            before = call('/api/caixa?recalcularDivida=true', 'PUT', {'saldo': 0, 'gastoMercadoria': debt})
            call(product_path + '/vender', 'PUT')
            sale = call('/api/pods/vendas')[0]
            assert 'dividaAbatida' not in sale, 'Internal accounting metadata leaked in API.'
            assert call('/api/caixa')['divida'] == max(0, debt - 25)
            call('/api/pods/vendas/' + str(sale['id']), 'DELETE')
            assert call('/api/caixa') == before
        call('/api/caixa?recalcularDivida=true', 'PUT', {'saldo': 0, 'gastoMercadoria': 0})
        print('Reversal with zero, partial and larger pre-existing debt: PASS')
        due = (datetime.date.today() + datetime.timedelta(days=1)).isoformat()
        call(product_path + '/vender?tipoVenda=A_PRAZO&dataVencimento=' + due, 'PUT')
        sales = call('/api/pods/vendas')
        assert len(sales) == 1 and sales[0]['statusPagamento'] == 'A_PRAZO'
        assert call('/api/caixa') == initial_cash
        sale_path = '/api/pods/vendas/' + str(sales[0]['id'])
        assert call(sale_path + '/pagar', 'PUT')['statusPagamento'] == 'PAGO'
        call(sale_path, 'DELETE')
        assert call('/api/caixa') == initial_cash
        print('Product CRUD, stock, cash sale, credit payment and reversals: PASS')
    finally:
        for sale in call('/api/pods/vendas'):
            if sale.get('marca') == marker and sale.get('sabor') == marker:
                call('/api/pods/vendas/' + str(sale['id']), 'DELETE')
        call(product_path, 'DELETE', expected=204)
        if call('/api/pods') == [] and call('/api/pods/vendas') == []:
            call('/api/caixa?recalcularDivida=true', 'PUT', {'saldo': 0, 'gastoMercadoria': 0})
    assert call('/api/pods') == [] and call('/api/pods/vendas') == []
    assert call('/api/caixa') == initial_cash
    print('Temporary records removed; empty store and original cash balance preserved.')
