import math, os, sys, pygame

LARG_PX, ALT_PX = 320, 180
ESCALA = 3
LARG, ALT = LARG_PX * ESCALA, ALT_PX * ESCALA
FPS, GRAV = 60, 0.25
P1_COR, P2_COR = (12, 52, 83), (241, 136, 29)
ELO_COR, ATIVO_COR, CHAVE_COR = (230, 250, 245), (95, 235, 125), (255, 212, 58)
BRANCO, PORTA_VERMELHA = (242, 246, 250), (235, 75, 75)
PASTA_SPRITES = os.path.join(os.path.dirname(os.path.abspath(__file__)), "sprites")


def img(nome):
    return pygame.image.load(os.path.join(PASTA_SPRITES, nome)).convert_alpha()


def aplicar_cor_botao(sprite, cor=PORTA_VERMELHA):
    tintado = sprite.copy()
    w, h = tintado.get_size()
    for y in range(h):
        for x in range(w):
            r, g, b, a = tintado.get_at((x, y))
            if a > 0:
                lum = max(r, g, b) / 255.0
                nr = min(255, int(cor[0] * (0.45 + 0.55 * lum)))
                ng = min(255, int(cor[1] * lum * 0.4))
                nb = min(255, int(cor[2] * lum * 0.4))
                tintado.set_at((x, y), (nr, ng, nb, a))
    return tintado


def carregar_sprites():
    spr = {"p1": {}, "p2": {}}
    for p in ("p1", "p2"):
        for e in ("idle", "walk1", "walk2", "jump"):
            for d in ("dir", "esq"):
                spr[p][f"{e}_{d}"] = img(f"{p}_{e}_{d}.png")
    for k in ("chave", "saida", "coluna", "lava", "movel", "chao_fase1", "chao_fase2"):
        spr[k] = img(f"{k}.png")
    for b in ("botao_a", "botao_b", "botao_c"):
        spr[f"{b}_off"] = aplicar_cor_botao(img(f"{b}_off.png"), PORTA_VERMELHA)
        spr[f"{b}_on"] = aplicar_cor_botao(img(f"{b}_on.png"), PORTA_VERMELHA)
    for pt in ("porta_a", "porta_b_azul", "porta_b_verm", "porta_c_verm", "porta_chave_on", "porta_chave_off"):
        spr[f"{pt}_v"], spr[f"{pt}_h"] = img(f"{pt}_v.png"), img(f"{pt}_h.png")
    return spr


def blit_tile(surf, tile, rect, dy=0):
    if rect.w <= 0 or rect.h <= 0:
        return
    sub = pygame.Surface((rect.w, rect.h), pygame.SRCALPHA)
    tw, th = tile.get_width(), tile.get_height()
    for y in range(0, rect.h, th):
        for x in range(0, rect.w, tw):
            sub.blit(tile, (x, y + dy))
    surf.blit(sub, (rect.x, rect.y))


def blit_fit(surf, sprite, rect, dy=0):
    if rect.w > 0 and rect.h > 0:
        surf.blit(pygame.transform.scale(sprite, (rect.w, rect.h)), (rect.x, rect.y + dy))


class Jogador:
    def __init__(self, x, y, teclas, sprites_jog):
        self.rect = pygame.Rect(x, y, 10, 12)
        self.vx = self.vy = self.passo = 0.0
        self.teclas, self.sprites = teclas, sprites_jog
        self.no_chao, self.olhando = False, 1

    def atualizar(self, keys, solidos):
        if keys[self.teclas[0]]:
            self.vx, self.olhando = -1.8, -1
        elif keys[self.teclas[1]]:
            self.vx, self.olhando = 1.8, 1
        else:
            self.vx *= 0.76
        if abs(self.vx) < 0.1:
            self.vx = 0.0
        if keys[self.teclas[2]] and self.no_chao:
            self.vy, self.no_chao = -4.65, False
        self.vy = min(5.2, self.vy + GRAV)
        self.mover(self.vx, 0, solidos)
        self.mover(0, self.vy, solidos)
        self.passo = self.passo + 0.25 if (self.no_chao and abs(self.vx) > 0.25) else 0.0

    def mover(self, dx, dy, solidos):
        self.rect.x = max(4, min(LARG_PX - 4 - self.rect.w, self.rect.x + int(round(dx))))
        for s in solidos:
            if s.w > 0 and s.h > 0 and self.rect.colliderect(s):
                self.rect.right = s.left if dx > 0 else self.rect.right
                self.rect.left = s.right if dx < 0 else self.rect.left
        self.rect.y += int(round(dy))
        self.no_chao = False
        for s in solidos:
            if s.w > 0 and s.h > 0 and self.rect.colliderect(s):
                if dy > 0:
                    self.rect.bottom, self.vy, self.no_chao = s.top, 0.0, True
                elif dy < 0:
                    self.rect.top, self.vy = s.bottom, 0.0

    def desenhar(self, surf):
        d = "dir" if self.olhando > 0 else "esq"
        if not self.no_chao:
            est = "jump"
        elif abs(self.vx) > 0.25:
            est = "walk1" if math.sin(self.passo) >= 0 else "walk2"
        else:
            est = "idle"
        surf.blit(self.sprites[f"{est}_{d}"], self.rect.topleft)


def desenhar_porta_vazado(surf, pt, cor_borda, cor_miolo, ticks):
    pulso = int(math.sin(ticks * 0.2) * 1)
    pygame.draw.rect(surf, cor_borda, pygame.Rect(pt.x - pulso, pt.y, pt.w + pulso * 2, pt.h), 2)
    pygame.draw.rect(surf, cor_miolo, pygame.Rect(pt.x + 2, pt.y + 2, max(1, pt.w - 4), max(1, pt.h - 4)), 1)


def rects_menu(fonte, tela_menu):
    if tela_menu == "CONTROLES":
        return []
    if tela_menu == "FASES":
        op = ["FASE 1: CAVERNA DO ELO", "FASE 2: FORNALHA DE LAVA", "VOLTAR"]
        return [pygame.Rect(42, 64 + i * 16, fonte.render(f"> {l}", True, BRANCO).get_width() + 6, 13) for i, l in enumerate(op)]
    op = ["JOGAR", "FASES", "CONTROLES", "SAIR"]
    out = []
    for i, l in enumerate(op):
        w = fonte.render(f"> {l}", True, BRANCO).get_width()
        out.append(pygame.Rect(LARG_PX // 2 - w // 2 - 3, 61 + i * 16, w + 6, 13))
    return out


def desenhar_menu(surf, fonte_titulo, fonte, ticks, sel, tela_menu, sprites):
    surf.fill((12, 18, 24))
    blit_tile(surf, sprites["chao_fase1"], pygame.Rect(0, 156, 320, 24))
    for cx in (64, 244):
        blit_fit(surf, sprites["coluna"], pygame.Rect(cx - 1, 138, 14, 18))
    flut = int(math.sin(ticks * 0.12) * 2)
    p1_d, p2_d = pygame.Rect(116, 144, 10, 12), pygame.Rect(194, 144 + flut, 10, 12)
    surf.blit(sprites["p1"]["idle_dir"], p1_d.topleft)
    surf.blit(sprites["p2"]["idle_esq"], p2_d.topleft)
    t = fonte_titulo.render("INFO-TOGETHER", True, (138, 214, 110))
    surf.blit(t, (LARG_PX // 2 - t.get_width() // 2, 24))
    if tela_menu == "CONTROLES":
        cx = pygame.Rect(38, 56, 244, 78)
        pygame.draw.rect(surf, (18, 26, 34), cx)
        pygame.draw.rect(surf, ELO_COR, cx, 1)
        linhas = [
            ("CONTROLES", CHAVE_COR),
            ("P1: A / D e W (pular)", P1_COR),
            ("P2: SETAS E/D e CIMA", P2_COR),
            ("R: resetar fase", BRANCO),
  DD          ("CLIQUE ou ESC para voltar", (160, 180, 195)),
        ]
        for i, (txt, cor) in enumerate(linhas):
            r = fonte.render(txt, True, cor)
            surf.blit(r, (LARG_PX // 2 - r.get_width() // 2, 61 + i * 13))
    else:
        if tela_menu == "FASES":
            cx = pygame.Rect(32, 56, 256, 76)
            pygame.draw.rect(surf, (18, 26, 34), cx)
            pygame.draw.rect(surf, ATIVO_COR, cx, 1)
            for i, l in enumerate(["FASE 1: CAVERNA DO ELO", "FASE 2: FORNALHA DE LAVA", "VOLTAR"]):
                surf.blit(fonte.render(f"{'> ' if i == sel else ' '}{l}", True, ATIVO_COR if i == sel else BRANCO), (44, 65 + i * 16))
        else:
            for i, l in enumerate(["JOGAR", "FASES", "CONTROLES", "SAIR"]):
                r = fonte.render(f"{'> ' if i == sel else ' '}{l}", True, ATIVO_COR if i == sel else BRANCO)
                surf.blit(r, (LARG_PX // 2 - r.get_width() // 2, 62 + i * 16))
    dica = fonte.render("MOUSE ou SETAS + ENTER: confirmar", True, (150, 170, 185))
    surf.blit(dica, (LARG_PX // 2 - dica.get_width() // 2, 164))


def construir_fase(idx):
    if idx == 0:
        return {
            "nome": "1. CAVERNA DO ELO",
            "fundo": (12, 18, 24),
            "tile_chao": "chao_fase1",
            "porta_a_cor": (158, 72, 255),
            "porta_b_cor": (80, 230, 220),
            "porta_c_cor": (255, 210, 75),
            "plataformas": [
                pygame.Rect(0, 156, 320, 24),
                pygame.Rect(16, 126, 76, 8),
                pygame.Rect(112, 108, 76, 8),
                pygame.Rect(218, 126, 86, 8),
                pygame.Rect(130, 74, 154, 8),
            ],
            "colunas": [pygame.Rect(68, 138, 12, 18), pygame.Rect(232, 138, 12, 18)],
            "lava": [],
            "moveis": [],
            "botao_a": pygame.Rect(34, 121, 12, 5),
            "botao_b": pygame.Rect(276, 151, 12, 5),
            "botao_c": pygame.Rect(0, 0, 0, 0),
            "porta_botao_b": pygame.Rect(0, 0, 0, 0),
            "porta_c": pygame.Rect(0, 0, 0, 0),
            "porta_a": pygame.Rect(80, 85, 7, 35),
            "chave": pygame.Rect(166, 94, 8, 8),
            "porta_chave": pygame.Rect(214, 32, 7, 32),
            "portais": [],
            "saida": pygame.Rect(256, 48, 16, 26),
        }
    return {
        "nome": "2. FORNALHA DE LAVA",
        "fundo": (28, 13, 14),
        "tile_chao": "chao_fase2",
        "porta_a_cor": PORTA_VERMELHA,
        "porta_b_cor": PORTA_VERMELHA,
        "porta_c_cor": PORTA_VERMELHA,
        "plataformas": [
            pygame.Rect(0, 156, 95, 24),
            pygame.Rect(225, 156, 95, 24),
            pygame.Rect(24, 120, 75, 8),
            pygame.Rect(122, 106, 76, 8),
            pygame.Rect(220, 118, 76, 8),
            pygame.Rect(85, 68, 150, 8),
        ],
        "colunas": [pygame.Rect(66, 138, 12, 18), pygame.Rect(240, 138, 12, 18)],
        "lava": [pygame.Rect(95, 162, 130, 18)],
        "moveis": [],
        "botao_a": pygame.Rect(42, 115, 12, 5),
        "botao_b": pygame.Rect(282, 151, 12, 5),
        "botao_c": pygame.Rect(126, 63, 12, 5),
        "porta_a": pygame.Rect(115, 80, 7, 20),
        "porta_botao_b": pygame.Rect(66, 90, 30, 7),
        "porta_c": pygame.Rect(220, 90, 30, 7),
        "chave": pygame.Rect(230, 145, 8, 8),
        "porta_chave": pygame.Rect(184, 27, 7, 35),
        "portais": [],
        "saida": pygame.Rect(150, 42, 16, 26),
    }


def objetivo_concluido(p1, p2, fase):
    portais, saida = fase["portais"], fase["saida"]
    if saida.w > 0 and saida.h > 0:
        return p1.rect.colliderect(saida) and p2.rect.colliderect(saida)
    if not portais:
        return False
    if len(portais) == 1:
        return p1.rect.colliderect(portais[0]) and p2.rect.colliderect(portais[0])
    return any(p1.rect.colliderect(pt) for pt in portais) and any(p2.rect.colliderect(pt) for pt in portais)


def main():
    pygame.init()
    tela = pygame.display.set_mode((LARG, ALT))
    pygame.display.set_caption("INFO-TOGETHER")
    surf, clock = pygame.Surface((LARG_PX, ALT_PX)), pygame.time.Clock()
    f_tit, fonte = pygame.font.SysFont("monospace", 16, bold=True), pygame.font.SysFont("monospace", 9, bold=True)
    sprites = carregar_sprites()
    p1 = Jogador(16, 140, (pygame.K_a, pygame.K_d, pygame.K_w), sprites["p1"])
    p2 = Jogador(34, 140, (pygame.K_LEFT, pygame.K_RIGHT, pygame.K_UP), sprites["p2"])
    estado, tela_menu, sel, fase_idx, total_fases = "MENU", "PRINCIPAL", 0, 0, 2
    fase = construir_fase(0)
    tem_chave = porta_chave_aberta = venceu_fase = venceu_jogo = False

    def carregar_fase(idx):
        nonlocal fase_idx, fase, tem_chave, porta_chave_aberta, venceu_fase, venceu_jogo
        fase_idx, fase = idx % total_fases, construir_fase(idx % total_fases)
        p1.rect.topleft, p2.rect.topleft = (16, 140), (34, 140)
        p1.vx = p1.vy = p2.vx = p2.vy = 0.0
        tem_chave = porta_chave_aberta = venceu_fase = venceu_jogo = False

    def acao_menu(idx):
        nonlocal estado, tela_menu, sel
        if tela_menu == "FASES":
            if idx in (0, 1):
                carregar_fase(idx)
                estado = "JOGANDO"
            else:
                tela_menu, sel = "PRINCIPAL", 1
        elif idx == 0:
            carregar_fase(0)
            estado = "JOGANDO"
        elif idx == 1:
            tela_menu, sel = "FASES", 0
        elif idx == 2:
            tela_menu = "CONTROLES"
        elif idx == 3:
            pygame.quit()
            sys.exit()

    carregar_fase(0)
    while True:
        clock.tick(FPS)
        ticks = pygame.time.get_ticks() // 16
        mx, my = pygame.mouse.get_pos()[0] // ESCALA, pygame.mouse.get_pos()[1] // ESCALA
        for ev in pygame.event.get():
            if ev.type == pygame.QUIT:
                pygame.quit()
                sys.exit()
            if ev.type == pygame.MOUSEMOTION and estado == "MENU":
                for i, r in enumerate(rects_menu(fonte, tela_menu)):
                    if r.collidepoint(mx, my):
                        sel = i
                        break
            if ev.type == pygame.MOUSEBUTTONDOWN and ev.button == 1:
                if estado == "MENU":
                    if tela_menu == "CONTROLES":
                        tela_menu, sel = "PRINCIPAL", 2
                    else:
                        for i, r in enumerate(rects_menu(fonte, tela_menu)):
                            if r.collidepoint(mx, my):
                                sel = i
                                acao_menu(i)
                                break
                elif venceu_jogo:
                    carregar_fase(0)
                elif venceu_fase:
                    carregar_fase(fase_idx + 1)
            if ev.type == pygame.KEYDOWN:
                if estado == "MENU":
                    if tela_menu == "CONTROLES" and ev.key in (pygame.K_RETURN, pygame.K_ESCAPE, pygame.K_SPACE):
                        tela_menu, sel = "PRINCIPAL", 2
                    elif tela_menu != "CONTROLES":
                        n = 3 if tela_menu == "FASES" else 4
                        if ev.key in (pygame.K_UP, pygame.K_w):
                            sel = (sel - 1) % n
                        elif ev.key in (pygame.K_DOWN, pygame.K_s):
                            sel = (sel + 1) % n
                        elif ev.key == pygame.K_ESCAPE and tela_menu == "FASES":
                            tela_menu, sel = "PRINCIPAL", 1
                        elif ev.key in (pygame.K_RETURN, pygame.K_SPACE):
                            acao_menu(sel)
                elif ev.key == pygame.K_r:
                    carregar_fase(fase_idx)
                elif ev.key == pygame.K_ESCAPE:
                    estado, tela_menu, sel = "MENU", "PRINCIPAL", 0
                elif ev.key in (pygame.K_RETURN, pygame.K_SPACE) and (venceu_jogo or venceu_fase):
                    carregar_fase(0 if venceu_jogo else fase_idx + 1)

        if estado == "MENU":
            desenhar_menu(surf, f_tit, fonte, ticks, sel, tela_menu, sprites)
        else:
            for mov in fase["moveis"]:
                mov.atualizar()
            keys = pygame.key.get_pressed()
            puxando = keys[pygame.K_SPACE]
            ba, bb, bc = fase["botao_a"], fase["botao_b"], fase["botao_c"]
            pt_b, porta_c, pa, pch = fase["porta_botao_b"], fase["porta_c"], fase["porta_a"], fase["porta_chave"]
            a_on = ba.w > 0 and ba.h > 0 and (p1.rect.colliderect(ba) or p2.rect.colliderect(ba))
            b_on = bb.w > 0 and bb.h > 0 and (p1.rect.colliderect(bb) or p2.rect.colliderect(bb))
            c_on = bc.w > 0 and bc.h > 0 and (p1.rect.colliderect(bc) or p2.rect.colliderect(bc))
            parede_aberta = (a_on or b_on) if fase_idx == 0 else a_on
            porta_b_solida = False if fase_idx == 0 else b_on
            if not tem_chave and (p1.rect.colliderect(fase["chave"]) or p2.rect.colliderect(fase["chave"])):
                tem_chave = True
            if tem_chave and not porta_chave_aberta and (p1.rect.colliderect(pch.inflate(8, 8)) or p2.rect.colliderect(pch.inflate(8, 8))):
                porta_chave_aberta = True
            solidos = fase["plataformas"] + fase["colunas"] + [m.rect for m in fase["moveis"]] + [
                r for r, ok in ((pa, not parede_aberta), (pt_b, porta_b_solida), (porta_c, c_on), (pch, not porta_chave_aberta)) if ok and r.w > 0 and r.h > 0
            ]
            if not venceu_fase and not venceu_jogo:
                p1.atualizar(keys, solidos)
                p2.atualizar(keys, solidos)
                if puxando:
                    dx, dy = p2.rect.centerx - p1.rect.centerx, p2.rect.centery - p1.rect.centery
                    if abs(dx) > 14:
                        inc = 0.24 if dx > 0 else -0.24
                        p1.vx, p2.vx = p1.vx + inc, p2.vx - inc
                    if dy < -12 and p1.no_chao:
                        p1.vy = min(p1.vy, -2.4)
                    elif dy > 12 and p2.no_chao:
                        p2.vy = min(p2.vy, -2.4)
            for lv in fase["lava"]:
                if p1.rect.colliderect(lv) or p2.rect.colliderect(lv):
                    p1.rect.topleft, p2.rect.topleft = (16, 140), (34, 140)
                    p1.vx = p1.vy = p2.vx = p2.vy = 0.0
                    break
            if objetivo_concluido(p1, p2, fase):
                venceu_jogo = fase_idx + 1 >= total_fases
                venceu_fase = not venceu_jogo

            surf.fill(fase["fundo"])
            for p in fase["plataformas"]:
                blit_tile(surf, sprites[fase["tile_chao"]], p)
            for c in fase["colunas"]:
                blit_fit(surf, sprites["coluna"], pygame.Rect(c.x - 1, c.y, c.w + 2, c.h))
            for m in fase["moveis"]:
                blit_tile(surf, sprites["movel"], m.rect)
            for lv in fase["lava"]:
                blit_tile(surf, sprites["lava"], lv, dy=int(math.sin(ticks * 0.2) * 1))
            for btn, on, nome in ((ba, a_on, "botao_a"), (bb, b_on, "botao_b"), (bc, c_on, "botao_c")):
                blit_fit(surf, sprites[f"{nome}_{'on' if on else 'off'}"], btn)
            if porta_b_solida:
                blit_fit(surf, sprites[f"{'porta_b_verm' if fase_idx == 1 else 'porta_b_azul'}_{'h' if pt_b.w >= pt_b.h else 'v'}"], pt_b)
            if c_on and porta_c.w > 0 and porta_c.h > 0:
                if fase_idx == 1:
                    blit_fit(surf, sprites[f"porta_c_verm_{'h' if porta_c.w >= porta_c.h else 'v'}"], porta_c)
                else:
                    desenhar_porta_vazado(surf, porta_c, fase["porta_c_cor"], ELO_COR, ticks)
            if not parede_aberta:
                blit_fit(surf, sprites[f"porta_a_{'h' if pa.w >= pa.h else 'v'}"], pa)
            if not porta_chave_aberta:
                est_pch = "on" if (fase_idx == 1 or tem_chave) else "off"
                blit_fit(surf, sprites[f"porta_chave_{est_pch}_{'h' if pch.w >= pch.h else 'v'}"], pch)
            if not tem_chave:
                ch = fase["chave"]
                surf.blit(sprites["chave"], (ch.x, ch.y + int(math.sin(ticks * 0.15) * 1.5)))
            for pt in fase["portais"]:
                desenhar_porta_vazado(surf, pt, fase["porta_a_cor"], fase["porta_b_cor"], ticks)
            if fase["saida"].w > 0 and fase["saida"].h > 0:
                blit_fit(surf, sprites["saida"], fase["saida"], dy=int(math.sin(ticks * 0.18) * 1))
            p1.desenhar(surf)
            p2.desenhar(surf)
            surf.blit(fonte.render(f"{fase['nome']} CH:{'OK' if tem_chave else '--'} ESC", True, BRANCO), (6, 4))
            if venceu_fase or venceu_jogo:
                pygame.draw.rect(surf, (10, 15, 20), (54, 64, 212, 36))
                pygame.draw.rect(surf, ATIVO_COR, (54, 64, 212, 36), 1)
                m1 = fonte.render("VOCE COMPLETOU AS 2 FASES!" if venceu_jogo else f"FASE {fase_idx + 1} CONCLUIDA!", True, ATIVO_COR)
                m2 = fonte.render("CLIQUE ou ENTER: REINICIAR" if venceu_jogo else "CLIQUE ou ENTER: PROXIMA FASE", True, BRANCO)
                surf.blit(m1, (LARG_PX // 2 - m1.get_width() // 2, 70))
                surf.blit(m2, (LARG_PX // 2 - m2.get_width() // 2, 84))

        pygame.transform.scale(surf, (LARG, ALT), tela)
        pygame.display.flip()


if __name__ == "__main__":
    main()