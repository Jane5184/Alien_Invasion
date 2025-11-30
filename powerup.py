import pygame
from pygame.sprite import Sprite

class PowerUp(Sprite):
    """代表游戏中可以拾取的道具。"""

    def __init__(self, ai_game, center_pos):
        super().__init__()
        self.screen = ai_game.screen
        self.settings = ai_game.settings

        # 道具类型 (目前只实现 ult_charge)
        self.type = 'ult_charge' 

        # 加载道具图片并获取其 rect。
        # 请确保 'images/powerup_ult_charge.jpg' 存在
        try:
            self.image = pygame.image.load('images/powerup_ult_charge.jpg').convert_alpha()
            # 调整道具大小
            self.image = pygame.transform.scale(self.image, (30, 30)) 
        except pygame.error:
            print(f"Warning: Could not load powerup image 'powerup_ult_charge.jpg'. Using placeholder.")
            self.image = pygame.Surface((30, 30), pygame.SRCALPHA)
            pygame.draw.circle(self.image, (0, 255, 255, 180), (15, 15), 15) # 绘制一个占位符圆圈

        self.rect = self.image.get_rect()
        self.rect.center = center_pos # 从外星人爆炸的位置掉落

        self.y = float(self.rect.y)

    def update(self):
        """向下移动道具。"""
        self.y += self.settings.powerup_speed
        self.rect.y = self.y

    def draw(self, screen):
        """在屏幕上绘制道具。"""
        screen.blit(self.image, self.rect)