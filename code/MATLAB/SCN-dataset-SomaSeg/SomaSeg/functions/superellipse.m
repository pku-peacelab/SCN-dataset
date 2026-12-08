function X=superellipse(t,ax,ay,e,T,b,r,lx,ly)

%e为超椭圆方圆控制量;
% ax为原椭圆x轴;
 %ay为原椭圆y轴;

x=abs(cos(t).^(2/e)).*ax.*sign(cos(t));
y=abs(sin(t).^(2/e)).*ay.*sign(sin(t));
%f=inline(abs(x(:,1)./ax).^(2/e)+abs(x(:,2)./ay).^(2/e),'ax','ay','x','e');

%figure,plot(x,y)
%沿y轴变尖
x1=(T*y/ay+1).*x;
y1=y;
%figure; plot(x1,y1)

% 沿y轴凹陷
Y=x1./(ay/b-y1);
x2=(ay/b-y1).*sin(Y);
y2=ay/b-(ay/b-y1).*cos(Y);
%figure,plot(x2,y2)
%旋转
r=-r/180*pi;
x3=x2.*cos(r)-y2.*sin(r);
y3=x2.*sin(r)+y2.*cos(r);
%figure; plot(x3,y3);
%平移
x4=x3+lx;
y4=y3+ly;
X(:,1)=x4;
X(:,2)=y4;
%figure; plot(x4,y4);
end