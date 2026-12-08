function [mov_data,Cn,ROI_Msk] = LoadData(OriginFolder_path,ROI_size)
%   LoadData 读入tif数据，可以选择中间一部分进行读入，一般ROI_size为1（全读入）
    
    if isempty(ROI_size)
        ROI_size = 1;
    end

    fileDir = dir(OriginFolder_path);
    videolength = size(fileDir,1)-2;
    
    try
        Y_tmp = imread([OriginFolder_path '\' fileDir(3).name]);
        mov_data = zeros(size(Y_tmp,1),size(Y_tmp,2),size(fileDir,1)-2);
    catch
        mov_data = [];
    end
    fprintf(1,'读入荧光视频\n         '); % 9个空格
    name_dirpath_all = Sortnat_Name(fileDir); 
    for i=1:videolength
        Y_tmp = [];
        Y_tmp = imread([OriginFolder_path '\' name_dirpath_all{i,1}]);
        if length(size(Y_tmp))>2
            Y_tmp = rgb2gray(Y_tmp);
        end
        mov_data(:,:,i) = Y_tmp;
        pause(0.00001);
        process=i/videolength*99;
        FIXS=fix(process);
        fprintf(1,'\b\b\b\b\b\b\b\b\b进度%3d.%-2d%%',FIXS,fix((process-FIXS)*99));
    end
    mov_data0 = mov_data;
    % 整理ROI
    [d1,d2,~] = size(mov_data(:,:,1));
    ROI_Msk = zeros(d1,d2);
    roiminx = max(1,round((d1 - d1*ROI_size)*0.5));
    roimaxx = min(d1,round(0.5*(d1+d1*ROI_size)));
    roiminy = max(1,round((d2 - d2*ROI_size)*0.5));
    roimaxy = min(d2,round(0.5*(d2+d2*ROI_size)));
    if (roimaxx>roiminx && roimaxy>roiminy)
        ROI_Msk(roiminx:roimaxx,roiminy:roimaxy)=1;
    else
        ROI_Msk = zeros(d1,d2);
    end
    ROI_Msk = logical(ROI_Msk);     
    Cn = mean(mov_data,3);
    fprintf(1,'\b\b\b\b\b\b\b\b\b进度%3d.%-2d%%',fix(100),fix((100-fix(100))*100));
    fprintf('\n');
end

