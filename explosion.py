import pygame
import random
import math  
from pygame.sprite import Sprite, Group

# 增强粒子类，实现颜色和大小的动态变化
class ExplosionParticle(Sprite):
    """增强版爆炸粒子类，带淡出和随机性，更像碎片"""
    def __init__(self, x, y, start_color, end_color):
        super().__init__()
        self.start_color = start_color
        self.end_color = end_color
        
        # 粒子大小更具随机性，模拟碎片
        self.size = random.randint(4, 10) 
        
        # 使用 Surface 绘制粒子，可以绘制更复杂的形状
        self.image = pygame.Surface((self.size, self.size), pygame.SRCALPHA)
        self.rect = self.image.get_rect(center=(x, y))
        
        self.x = float(x) 
        self.y = float(y)
        
        # 随机速度和方向
        angle = random.uniform(0, 2 * math.pi) 
        speed = random.uniform(2, 10) # 速度更快，散开感
        self.vel_x = speed * math.cos(angle) 
        self.vel_y = speed * math.sin(angle) 
        
        self.max_lifetime = random.randint(25, 50) # 寿命更长一点
        self.lifetime = self.max_lifetime
        self.alpha = 255

    def update(self):
        """更新粒子位置和状态"""
        self.x += self.vel_x
        self.y += self.vel_y
        self.rect.center = (int(self.x), int(self.y))
        
        self.lifetime -= 1
        
        # 逐渐降低 alpha 值，实现淡出
        self.alpha = int(255 * (self.lifetime / self.max_lifetime))
        
        if self.lifetime <= 0: 
            self.kill()

    def draw(self, screen):
        """绘制粒子，并计算渐变色和形状"""
        if self.alpha > 0:
            progress = 1.0 - (self.lifetime / self.max_lifetime)
            
            # 颜色渐变计算
            r = int(self.start_color[0] + progress * (self.end_color[0] - self.start_color[0]))
            g = int(self.start_color[1] + progress * (self.end_color[1] - self.start_color[1]))
            b = int(self.start_color[2] + progress * (self.end_color[2] - self.start_color[2]))
            
            final_color = (r, g, b, self.alpha)
            
            # 清空粒子 Surface，确保每次绘制都是新的
            self.image.fill((0, 0, 0, 0)) 
            
            # 绘制不同形状的粒子，模拟碎片感
            shape_type = random.randint(0, 2)
            if shape_type == 0: # 圆形
                pygame.draw.circle(self.image, final_color, 
                                   (self.size // 2, self.size // 2), 
                                   self.size // 2)
            elif shape_type == 1: # 方形
                pygame.draw.rect(self.image, final_color, 
                                 (0, 0, self.size, self.size))
            else: # 三角形 (一个简单的实现)
                points = [(self.size // 2, 0), (0, self.size), (self.size, self.size)]
                pygame.draw.polygon(self.image, final_color, points)
            
            # 将粒子 Surface 绘制到屏幕上
            screen.blit(self.image, self.rect)


class Explosion(Sprite):
    """增强版爆炸效果类，带光圈和粒子群"""
    def __init__(self, ai_game, center, explosion_type='bullet'):
        super().__init__()
        self.screen = ai_game.screen
        self.center = center
        
        # 根据爆炸类型定义颜色和参数
        if explosion_type == 'ultimate':
            # 大招爆炸：深绿色/亮绿色系，更大，更持久，粒子更多
            self.start_color = (0, 255, 0)   # 亮绿色
            self.end_color = (0, 150, 0)     # 深绿色
            self.particle_count = 50         # 粒子数量更多
            self.max_radius = 50             # 光圈更大
            self.radius_speed = 4
        else:
            # 普通子弹爆炸：浅绿色/白色系，普通大小
            self.start_color = (150, 255, 150) # 浅绿色
            self.end_color = (50, 200, 50)     # 偏绿
            self.particle_count = 25
            self.max_radius = 30
            self.radius_speed = 3
            
        self.current_radius = 1
        self.particles = Group()
        self._create_particles()
        
    def _create_particles(self):
        """生成粒子"""
        for _ in range(self.particle_count):
            particle = ExplosionParticle(self.center[0], self.center[1], 
                                         self.start_color, self.end_color)
            self.particles.add(particle)

    def update(self):
        """更新爆炸状态"""
        # 更新光圈大小
        if self.current_radius < self.max_radius:
            self.current_radius += self.radius_speed
        else:
            self.current_radius = self.max_radius # 确保光圈不再增长
            
        # 更新粒子
        self.particles.update()
        
        # 当光圈达到最大值且所有粒子都消失时，移除爆炸对象
        if self.current_radius == self.max_radius and not self.particles:
            self.kill()

        
    def draw(self, screen):
        """绘制爆炸光圈和粒子"""
        # 绘制粒子
        for particle in self.particles:
            particle.draw(screen)
            
        # 绘制爆炸光圈 (光晕)
        if self.current_radius > 0 and self.current_radius <= self.max_radius:
            # 透明度根据光圈大小变化，从亮到暗
            alpha = int(255 * (1 - (self.current_radius / self.max_radius))) if self.max_radius > 0 else 0
            if alpha < 0: alpha = 0

            # 颜色也可能随之渐变，与粒子保持一致
            progress = self.current_radius / self.max_radius if self.max_radius > 0 else 0
            r = int(self.start_color[0] + progress * (self.end_color[0] - self.start_color[0]))
            g = int(self.start_color[1] + progress * (self.end_color[1] - self.start_color[1]))
            b = int(self.start_color[2] + progress * (self.end_color[2] - self.start_color[2]))

            current_color_alpha = (r, g, b, alpha)
            
            # 使用 Surface 实现柔和光晕
            glow_surf_size = self.current_radius * 2
            if glow_surf_size <= 0: # 避免创建无效 Surface
                return

            glow_surf = pygame.Surface((glow_surf_size, glow_surf_size), pygame.SRCALPHA)
            
            pygame.draw.circle(glow_surf, current_color_alpha, 
                              (self.current_radius, self.current_radius), 
                              self.current_radius)
            
            screen.blit(glow_surf, 
                           (self.center[0] - self.current_radius, 
                            self.center[1] - self.current_radius))