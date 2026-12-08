function [OutputImgs,img_path_list] = ReadImgList(folder, file_type, ListLength)

folder = [folder, '/'];

files = dir(strcat(folder,'*.',file_type));%获取该文件夹中所有jpg格式的图像  

Order_array = [];
for i=1:ListLength
    Name=files(i).name;
    idx=strfind(Name,'.');
    NameStartIdx = max((idx(1)-4),1);
    Order=str2num(Name(NameStartIdx:(idx(1)-1)));
    Order_array = [Order_array,Order];
%     img_path_list(Order)=files(i);
end

[~, I] = sort(Order_array);

for ii = 1:ListLength
    img_path_list(ii) = files(I(ii));
end


img_num = length(img_path_list);%获取图像总数量  
if img_num > 0 %有满足条件的图像
    
     img1 = imread(strcat(folder,img_path_list(1).name));
     
     img1_shape = size(img1);
     
     
     for j = 1:ListLength %逐一读取图像  
        
                image_name = img_path_list(j).name;% 图像名  
                image =  imread(strcat(folder,image_name));  
                fprintf('%d %d %s\n',i,j,strcat(folder,image_name));% 显示正在处理的图像名
                if ndims(image)>2
                    color(:,:,:,j) = image;
                else
                    BW(:,:,j) = image;
                end
                
    end

end

if ndims(image)==2
%     BW = Rescale3D(BW,0,1);
    OutputImgs = BW;
else
     OutputImgs = color;
end


end

